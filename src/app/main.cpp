// plesetsk-topol-m: standalone Qt 6 layer-shell widget (CONTRACT 7.1).
#include "cues.h"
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

    SurfaceOptions opt;
    opt.heroOutput = p.isSet("hero") ? p.value("hero") : an.output;
    opt.testPattern = p.isSet("test-pattern");
    opt.devTrigger = p.isSet("dev-trigger");
    opt.probe = p.isSet("probe");
    opt.hdrRequested = !sdr;
    opt.sdrTransform = p.isSet("sdr-transform");
    Surfaces surfaces(&engine, &seq, opt);
    if (!surfaces.create()) return 4;
    if (p.isSet("fire-after"))
        QTimer::singleShot(p.value("fire-after").toInt(), &seq, &Sequence::start);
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
