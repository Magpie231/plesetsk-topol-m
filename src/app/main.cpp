// plesetsk-topol-m: standalone Qt 6 layer-shell widget (CONTRACT 7.1).
#include "cues.h"
#include "audioengine.h"
#include "noise.h"
#include "offline.h"
#include "premultexture.h"
#include "sequence.h"
#include "surfaces.h"
#include <QCommandLineParser>
#include <QDir>
#include <QGuiApplication>
#include <QLoggingCategory>
#include <QQmlContext>
#include <qqml.h>
#include <QQmlEngine>
#include <QQuickWindow>
#include <QSurfaceFormat>
#include <QTemporaryDir>
#include <QTimer>
#include <cmath>
#include <cstdio>
#include <memory>

Q_LOGGING_CATEGORY(lcMain, "ptm.main")

static int roundTrip(QQmlEngine *engine, const QString &keepDir);

int main(int argc, char **argv)
{
    // The mode decides the platform and graphics API, so look before Qt starts.
    bool offline = false, sdr = false;
    for (int i = 1; i < argc; ++i) {
        const QByteArray a(argv[i]);
        if (a == "--offline" || a == "--roundtrip" || a == "--dump-cues") offline = true;
        if (a == "--sdr") sdr = true;
    }
    if (offline) {
        qputenv("QT_QPA_PLATFORM", "offscreen");
        qputenv("QT_QUICK_BACKEND", "rhi");   // offscreen would otherwise pick the software renderer
        QSurfaceFormat fmt;
        fmt.setVersion(4, 5);
        fmt.setProfile(QSurfaceFormat::CoreProfile);
        QSurfaceFormat::setDefaultFormat(fmt);
        QQuickWindow::setGraphicsApi(QSGRendererInterface::OpenGL);
    } else {
        QQuickWindow::setGraphicsApi(QSGRendererInterface::Vulkan);
        QQuickWindow::setDefaultAlphaBuffer(true);
        // Ask Qt Quick for an extended-linear-sRGB FP16 swap chain. Qt falls
        // back to SDR if the compositor does not offer one; the result is
        // logged per surface. The matching colour description is set per
        // window in surfaces.cpp.
        if (!sdr && !qEnvironmentVariableIsSet("QSG_RHI_HDR")) qputenv("QSG_RHI_HDR", "scrgb");
    }
    QGuiApplication app(argc, argv);
    QCoreApplication::setApplicationName("plesetsk-topol-m");
    qSetMessagePattern("%{time hh:mm:ss.zzz} %{category} %{if-warning}WARNING %{endif}%{if-critical}ERROR %{endif}%{message}");

    QCommandLineParser p;
    p.setApplicationDescription("Plesetsk Topol-M launch widget (Phase 5 scaffold)");
    p.addHelpOption();
    p.addOptions({
        {"docs", "Directory holding CONTRACT.md and TIMELINE_CUES.md.", "dir", PTM_REPO_ROOT "/docs"},
        {"repo", "Repository root, for assets/processed.", "dir", PTM_REPO_ROOT},
        {"hero", "Hero output name (default: anchors canvas.output).", "name"},
        {"sdr", "Do not request an HDR swap chain."},
        {"sdr-transform", "Keep the SDR tone map on an HDR swap chain (calibration only)."},
        {"test-pattern", "Draw the calibration pattern instead of an empty scene."},
        {"dev-trigger", "A click on A05 starts the sequence (scaffold only)."},
        {"fire-after", "Start the sequence after this many milliseconds.", "ms"},
        {"quit-after-sequence", "Exit when the sequence has returned to idle."},
        {"probe", "Map the widget, print its surface report, and exit."},
        {"map-on-demand", "Map the overlay and side surfaces only when needed (the pre-v1.9 behaviour, for comparison)."},
        {"no-audio", "Do not open a PipeWire stream."},
        {"audio-target", "Play to this sink node instead of the default sink.", "name"},
        {"audio-no-reconnect", "Do not move to another sink if the target disappears (tests)."},
        {"audio-probe", "Measure and print the sink latency L_audio, then exit."},
        {"video-latency-ms", "Display latency L_video used for A/V compensation.", "ms", "16.7"},
        {"offline", "Render frame(t) to files without mapping any surface."},
        {"tick", "Offline: 120 Hz tick since C00.", "n", "0"},
        {"size", "Offline: frame size (default: the anchors canvas).", "WxH"},
        {"out", "Offline: tone-mapped, dithered 8-bit PNG.", "file"},
        {"exr", "Offline: scene-linear half-float OpenEXR.", "file"},
        {"stats", "Offline: print scene-linear luminance sum and peak."},
        {"bloom-k", "Offline: force the bloom mix (0 to 0.15) with the emitter at full.", "k"},
        {"roundtrip", "Run the premultiplied texture round-trip test."},
        {"keep", "Round trip: keep the test image in this directory.", "dir"},
        {"dump-cues", "Print the parsed cues and anchors and exit."},
    });
    p.process(app);

    ptm::Timeline timeline;
    try {
        timeline = ptm::Timeline::load(p.value("docs"));
    } catch (const std::exception &e) {
        qCCritical(lcMain).noquote() << e.what();
        return 2;
    }
    if (!timeline.locked())
        qCWarning(lcMain) << "the canonical blocks are not locked";
    const ptm::Anchors &an = timeline.anchors();
    qCInfo(lcMain).noquote() << "cues:" << timeline.cues().size() << "end tick" << timeline.endTick()
                             << "canvas" << an.output << an.widthPx << "x" << an.heightPx;
    if (p.isSet("dump-cues")) {
        for (const ptm::Cue &q : timeline.cues())
            std::printf("%s %-24s tick %4d dur %3d tol %d  envelopes: %s\n", qPrintable(q.id), qPrintable(q.name),
                        q.tick, q.durTicks, q.tolTicks, qPrintable(QStringList(q.envelopes.keys()).join(' ')));
        std::printf("A05 trigger %g %g %g %g  A07 %g %g\n", an.hoverTrigger.x(), an.hoverTrigger.y(),
                    an.hoverTrigger.width(), an.hoverTrigger.height(), an.ignitionOrigin.x(), an.ignitionOrigin.y());
        return 0;
    }

    const ptm::DitherNoise noise = ptm::loadDitherNoise(p.value("repo"));
    if (noise.placeholder)
        qCWarning(lcMain) << "dither noise: built-in stand-in in use; the baked bluenoise_256.png is not present yet";
    else
        qCInfo(lcMain).noquote() << "dither noise:" << noise.source;

    Sequence seq(timeline);

    // Audio stems, mix and micro-impulse. A problem here must never stop the
    // launch (CONTRACT 8): it is reported and the sequence runs silent.
    ptm::AudioBank bank;
    ptm::Mix mix;
    ptm::Impulse impulse;
    bool haveAudio = false;
    try {
        bank = ptm::AudioBank::load(p.value("repo"));
        mix = ptm::renderMix(timeline, ptm::planMix(timeline, bank));
        impulse = ptm::Impulse::build(timeline, bank);
        seq.setImpulse(&impulse);
        haveAudio = true;
        qCInfo(lcMain, "audio: %d stems, mix %.2f s, peak %.2f dBFS", int(bank.stems().size()),
               double(mix.frames()) / ptm::kSampleRate, mix.peakDbfs());
    } catch (const std::exception &e) {
        qCWarning(lcMain).noquote() << "audio unavailable, running silent:" << e.what();
    }
    QQmlEngine engine;
    RawTexture::setNoise(noise);
    qmlRegisterType<RawTexture>("Ptm.Native", 1, 0, "RawTexture");
    engine.rootContext()->setContextProperty("seq", &seq);

    if (p.isSet("roundtrip"))
        return roundTrip(&engine, p.value("keep"));

    if (p.isSet("offline")) {
        QSize size(an.widthPx, an.heightPx);
        if (p.isSet("size")) {
            const QStringList wh = p.value("size").split('x');
            if (wh.size() == 2) size = QSize(wh[0].toInt(), wh[1].toInt());
        }
        seq.setTick(p.value("tick").toInt());
        QVariantMap props{{"testPattern", p.isSet("test-pattern")}};
        if (p.isSet("bloom-k")) props.insert("bloomOverride", p.value("bloom-k").toDouble());
        OfflineRenderer r(&engine, QUrl("qrc:/qml/OfflineFrame.qml"), size, OfflineRenderer::Half, props);
        if (!r.ok()) return 3;
        int rc = 0;
        if (p.isSet("out")) {
            r.setProperty("encoding", 0);
            const FloatFrame f = r.render();
            if (!f.valid() || !f.toImage8().save(p.value("out"), "PNG")) rc = 3;
            else std::printf("frame tick=%d size=%dx%d png=%s\n", seq.tick(), f.size.width(), f.size.height(),
                             qPrintable(p.value("out")));
        }
        if (p.isSet("exr") || p.isSet("stats")) {
            r.setProperty("encoding", 2);
            const FloatFrame f = r.render();
            if (!f.valid()) rc = 3;
            else {
                if (p.isSet("exr") && !f.writeExr(p.value("exr"))) rc = 3;
                std::printf("scene tick=%d size=%dx%d luminance_sum=%.6f peak=%.6f\n", seq.tick(), f.size.width(),
                            f.size.height(), f.luminanceSum(), double(f.maxValue()));
            }
        }
        return rc;
    }

    // PipeWire stream. It is opened at launch to measure the sink latency
    // L_audio, then left inactive until a sequence starts.
    std::unique_ptr<AudioEngine> audio;
    const double videoLatencyMs = p.value("video-latency-ms").toDouble();
    if (haveAudio && !p.isSet("no-audio")) {
        AudioEngine::Options ao;
        ao.target = p.value("audio-target");
        ao.dontReconnect = p.isSet("audio-no-reconnect");
        audio = std::make_unique<AudioEngine>(&mix, bank.byName("a01_guard_clack"), ao);
        if (!audio->connected()) audio.reset();
    }
    double launchLatencyMs = -1;
    QTimer latencyProbe;
    int probeTicks = 0;
    QObject::connect(&latencyProbe, &QTimer::timeout, &app, [&] {
        const double l = audio ? audio->latencyMs() : -1;
        if (l < 0 && ++probeTicks < 100) return;          // up to 2 s for the sink to start
        latencyProbe.stop();
        launchLatencyMs = l;
        if (l >= 0) qCInfo(lcMain, "AUDIO L_audio=%.1f ms at launch (sink latency reported by PipeWire)", l);
        else qCWarning(lcMain, "AUDIO L_audio unknown: no sink answered within 2 s; no compensation until one does");
        if (audio && !seq.running()) audio->setActive(false);
        if (p.isSet("audio-probe")) {
            std::printf("L_audio_ms=%.1f\n", l);
            QCoreApplication::exit(l >= 0 ? 0 : 1);
        }
    });
    if (audio) latencyProbe.start(20);
    else if (p.isSet("audio-probe")) { std::printf("L_audio_ms=-1\n"); return 1; }

    // Click 2. Visual t = 0 = click2 + max(0, L_audio - L_video) (CONTRACT 8),
    // plus two terms the formula needs in practice:
    //   - the mix's lead-in (10 ms), so the thud's attack is not cut;
    //   - one graph cycle plus 2 ms, because audio can only be handed over at
    //     the next cycle, up to a whole quantum after the click.
    // The sound for t = 0 is then heard L_video after the clock reaches
    // t = 0, together with the image.
    seq.setCommitHook([&](qint64 click) {
        if (!audio) {
            qCInfo(lcMain, "SYNC silent run: t0 = click2");
            return click;
        }
        audio->setActive(true);
        double l = audio->latencyMs();
        if (l < 0) l = launchLatencyMs;                   // the stream was idle: use the launch value
        const double leadMs = 1e3 * double(mix.origin) / ptm::kSampleRate;
        const double cycleMs = audio->quantumMs() + 2.0;
        const double waitMs = std::max(0.0, std::max(0.0, l) - videoLatencyMs) + leadMs + cycleMs;
        const qint64 t0 = click + qint64(waitMs * 1e6);
        audio->arm(t0 + qint64(videoLatencyMs * 1e6));
        qCInfo(lcMain, "SYNC L_audio=%.1f ms L_video=%.1f ms lead-in=%.1f ms graph cycle=%.1f ms -> visual t0 = click2 + %.1f ms",
               l, videoLatencyMs, leadMs, cycleMs, waitMs);
        return t0;
    });
    Surfaces *surfacesPtr = nullptr;
    QObject::connect(&seq, &Sequence::runningChanged, &app, [&] {
        if (seq.running()) {
            // Frames presented while idle, before this launch.
            if (surfacesPtr)
                for (const Surfaces::FrameCount &c : surfacesPtr->frameCounts())
                    qCInfo(lcMain, "FRAMES before launch: %s total=%lld dormant=%lld", qPrintable(c.role), c.total, c.dormant);
            if (surfacesPtr) surfacesPtr->resetFrameCounts();
            return;
        }
        const double want = double(timeline.endTick()) / timeline.tickHz();
        qCInfo(lcMain, "SEQUENCE finished: ran %.3f s (nominal %.3f s), longest clock gap %.1f ms after tick %d",
               seq.lastRunSeconds(), want, seq.maxPollGapMs(), seq.maxPollGapTick());
        QStringList stalls;
        for (const Sequence::Stall &s : seq.stalls()) stalls << QString("%1 ms after tick %2").arg(s.ms, 0, 'f', 1).arg(s.tick);
        qCInfo(lcMain).noquote() << "STALLS over 8.33 ms on the GUI thread:" << seq.stalls().size()
                                 << (stalls.isEmpty() ? QString() : "(" + stalls.join(", ") + ")");
        if (surfacesPtr)
            for (const Surfaces::FrameCount &c : surfacesPtr->frameCounts())
                qCInfo(lcMain, "FRAMES %s total=%lld dormant=%lld longest live frame gap %.1f ms at tick %d", qPrintable(c.role),
                       c.total, c.dormant, c.maxLiveGapMs, c.maxLiveGapTick);
        if (audio) {
            const AudioEngine::Stats st = audio->stats();
            qCInfo(lcMain, "AUDIO summary: state=%s played=%.3f s of %.3f s, resyncs=%lld, first buffer placed %.2f ms from target",
                   qPrintable(st.state), double(st.framesPlayed) / ptm::kSampleRate,
                   double(mix.frames()) / ptm::kSampleRate, (long long)st.resyncs, double(st.firstFrameErrorNs) * 1e-6);
            audio->disarm();
            audio->setActive(false);
        }
    });

    SurfaceOptions opt;
    opt.heroOutput = p.isSet("hero") ? p.value("hero") : an.output;
    opt.testPattern = p.isSet("test-pattern");
    opt.devTrigger = p.isSet("dev-trigger");
    opt.probe = p.isSet("probe");
    opt.mapOnDemand = p.isSet("map-on-demand");
    opt.hdrRequested = !sdr;
    opt.sdrTransform = p.isSet("sdr-transform");
    Surfaces surfaces(&engine, &seq, opt);
    if (!surfaces.create()) return 4;
    surfacesPtr = &surfaces;
    if (p.isSet("fire-after")) {
        // Stands in for the two clicks until the Phase 6 guard exists:
        // Click 1 (guard clack) 600 ms before click 2.
        const int ms = p.value("fire-after").toInt();
        if (audio && ms >= 600)
            QTimer::singleShot(ms - 600, &app, [&] { audio->setActive(true); audio->playClick(); });
        QTimer::singleShot(ms, &seq, &Sequence::start);
    }
    if (p.isSet("quit-after-sequence")) {
        QObject::connect(&seq, &Sequence::runningChanged, &app, [&] {
            if (!seq.running()) QTimer::singleShot(200, &app, &QCoreApplication::quit);
        });
    }
    return app.exec();
}

// Writes a 16-bit premultiplied test image, loads it through the texture
// provider, draws it 1:1 into a float target and compares every texel.
static int roundTrip(QQmlEngine *engine, const QString &keepDir)
{
    const int N = 64;
    QImage img(N, N, QImage::Format_RGBA64);
    for (int y = 0; y < N; ++y) {
        auto *l = reinterpret_cast<quint16 *>(img.scanLine(y));
        for (int x = 0; x < N; ++x) {
            const quint16 a = quint16((x * 1040 + 17) % 65536);
            l[x * 4 + 3] = a;
            l[x * 4 + 0] = quint16(quint32(a) * ((y * 37 + 1) % 64) / 63);
            l[x * 4 + 1] = quint16(quint32(a) * ((x + y) % 64) / 63);
            l[x * 4 + 2] = quint16(a ? (x * 131 + y * 7) % (a + 1) : 0);
        }
    }
    // A known edge texel: half coverage, awkward values.
    auto *e = reinterpret_cast<quint16 *>(img.scanLine(10)) + 20 * 4;
    e[0] = 32768; e[1] = 12345; e[2] = 1; e[3] = 32768;

    QTemporaryDir tmp;
    const QString dir = keepDir.isEmpty() ? tmp.path() : keepDir;
    QDir().mkpath(dir);
    const QString path = dir + "/premul_roundtrip.png";
    // Saved as plain RGBA64, the PNG holds the premultiplied values verbatim.
    if (!img.save(path, "PNG")) return 3;

    int rc = 0;
    for (auto precision : {OfflineRenderer::Float, OfflineRenderer::Half}) {
        OfflineRenderer r(engine, QUrl("qrc:/qml/RoundTrip.qml"), QSize(N, N), precision,
                          {{"testImage", path}});
        if (!r.ok()) return 3;
        const FloatFrame f = r.render();
        if (!f.valid()) return 3;
        double maxErr = 0;
        for (int y = 0; y < N; ++y) {
            auto *l = reinterpret_cast<const quint16 *>(img.constScanLine(y));
            for (int i = 0; i < N * 4; ++i)
                maxErr = std::max(maxErr, std::fabs(double(f.rgba[size_t(y) * N * 4 + i]) * 65535.0 - l[i]));
        }
        const float *t = f.rgba.data() + (10 * N + 20) * 4;
        const bool isFloat = precision == OfflineRenderer::Float;
        // 32-bit float holds 16-bit values exactly. A half-float target has
        // 11 significant bits, so one step in the top octave is 32 of these
        // 16-bit units (0.125 of an 8-bit step).
        const double limit = isFloat ? 0.01 : 32.5;
        const bool pass = maxErr <= limit;
        std::printf("roundtrip target=%s max_error=%.4f LSB16 (limit %.2f) edge_texel=[%.2f %.2f %.2f %.2f] expect=[32768 12345 1 32768] %s\n",
                    isFloat ? "RGBA32F" : "RGBA16F", maxErr, limit, t[0] * 65535.0, t[1] * 65535.0, t[2] * 65535.0,
                    t[3] * 65535.0, pass ? "PASS" : "FAIL");
        if (!pass) rc = 1;
    }
    return rc;
}
