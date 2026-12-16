#include "selfcheck.h"
#include "offline.h"
#include <QFile>
#include <QFloat16>
#include <QJsonArray>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <functional>
#include <vector>

namespace selfcheck {
namespace {

// The file's own values, read without the asset loader.
QImage fileOf(const ptm::Assets &assets, const QString &id)
{
    return QImage(assets.dir() + "/" + assets.entry(id).value("file").toString());
}

void toLab(const float *rgb, double lab[3])
{
    // Linear Rec.709 -> XYZ (D65) -> CIELAB.
    const double r = std::max(0.0f, rgb[0]), g = std::max(0.0f, rgb[1]), b = std::max(0.0f, rgb[2]);
    const double x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047;
    const double y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b;
    const double z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883;
    const auto f = [](double t) { return t > 216.0 / 24389.0 ? std::cbrt(t) : (24389.0 / 27.0 * t + 16.0) / 116.0; };
    lab[0] = 116.0 * f(y) - 16.0;
    lab[1] = 500.0 * (f(x) - f(y));
    lab[2] = 200.0 * (f(y) - f(z));
}

} // namespace

double deltaE2000(const double l1[3], const double l2[3])
{
    const double pi = 3.14159265358979323846, rad = pi / 180.0;
    const double c1 = std::hypot(l1[1], l1[2]), c2 = std::hypot(l2[1], l2[2]);
    const double cm = 0.5 * (c1 + c2), cm7 = std::pow(cm, 7.0);
    const double g = 0.5 * (1.0 - std::sqrt(cm7 / (cm7 + 6103515625.0)));
    const double a1 = (1.0 + g) * l1[1], a2 = (1.0 + g) * l2[1];
    const double cp1 = std::hypot(a1, l1[2]), cp2 = std::hypot(a2, l2[2]);
    const auto hue = [&](double a, double b) {
        if (a == 0 && b == 0) return 0.0;
        const double h = std::atan2(b, a) / rad;
        return h < 0 ? h + 360.0 : h;
    };
    const double h1 = hue(a1, l1[2]), h2 = hue(a2, l2[2]);
    const double dL = l2[0] - l1[0], dC = cp2 - cp1;
    double dh = 0;
    if (cp1 * cp2 != 0) {
        dh = h2 - h1;
        if (dh > 180) dh -= 360;
        else if (dh < -180) dh += 360;
    }
    const double dH = 2.0 * std::sqrt(cp1 * cp2) * std::sin(0.5 * dh * rad);
    const double lm = 0.5 * (l1[0] + l2[0]), cpm = 0.5 * (cp1 + cp2);
    double hm = h1 + h2;
    if (cp1 * cp2 != 0) {
        if (std::fabs(h1 - h2) <= 180) hm *= 0.5;
        else hm = hm < 360 ? 0.5 * (hm + 360) : 0.5 * (hm - 360);
    }
    const double t = 1 - 0.17 * std::cos((hm - 30) * rad) + 0.24 * std::cos(2 * hm * rad)
                     + 0.32 * std::cos((3 * hm + 6) * rad) - 0.20 * std::cos((4 * hm - 63) * rad);
    const double dTheta = 30 * std::exp(-std::pow((hm - 275) / 25, 2.0));
    const double cpm7 = std::pow(cpm, 7.0);
    const double rc = 2 * std::sqrt(cpm7 / (cpm7 + 6103515625.0));
    const double sl = 1 + 0.015 * (lm - 50) * (lm - 50) / std::sqrt(20 + (lm - 50) * (lm - 50));
    const double sc = 1 + 0.045 * cpm, sh = 1 + 0.015 * cpm * t;
    const double rt = -std::sin(2 * dTheta * rad) * rc;
    return std::sqrt(std::pow(dL / sl, 2.0) + std::pow(dC / sc, 2.0) + std::pow(dH / sh, 2.0) + rt * (dC / sc) * (dH / sh));
}

int textures(QQmlEngine *engine, const ptm::Assets &assets)
{
    int rc = 0;
    // ---- (a) premultiplied edge texel, (c) 16-bit precision: one sprite, every texel ----
    const QString name = "lid_closed";
    const ptm::PlateInfo info = assets.plate(name);
    const QImage file = fileOf(assets, info.source + "_albedo");
    if (file.isNull() || file.format() != QImage::Format_RGBA64) {
        std::printf("G.5 FAIL cannot read %s_albedo independently\n", qPrintable(info.source));
        return 1;
    }
    QPoint edge(-1, -1);
    for (int y = info.box.top(); y <= info.box.bottom() && edge.x() < 0; ++y) {
        const auto *l = reinterpret_cast<const quint16 *>(file.constScanLine(y));
        for (int x = info.box.left(); x <= info.box.right(); ++x) {
            const quint16 a = l[x * 4 + 3];
            if (a > 20000 && a < 45000 && l[x * 4] > 256) { edge = QPoint(x, y); break; }
        }
    }
    for (auto precision : {OfflineRenderer::Float, OfflineRenderer::Half}) {
        const bool isFloat = precision == OfflineRenderer::Float;
        OfflineRenderer r(engine, QUrl("qrc:/qml/RoundTrip.qml"), info.box.size(), precision,
                          {{"testImage", "asset:" + name + ".albedo"}});
        if (!r.ok()) return 3;
        const FloatFrame f = r.render();
        if (!f.valid()) return 3;
        double maxErr = 0;
        for (int y = 0; y < info.box.height(); ++y) {
            const auto *l = reinterpret_cast<const quint16 *>(file.constScanLine(info.box.y() + y)) + size_t(info.box.x()) * 4;
            const float *g = f.rgba.data() + size_t(y) * info.box.width() * 4;
            for (int i = 0; i < info.box.width() * 4; ++i) maxErr = std::max(maxErr, std::fabs(double(g[i]) * 65535.0 - l[i]));
        }
        const double limit = isFloat ? 0.5 : 32.5;
        std::printf("G.5(c) %s_albedo %dx%d through %s: max error %.4f LSB16 over every texel (limit %.1f) %s\n",
                    qPrintable(info.source), info.box.width(), info.box.height(), isFloat ? "RGBA32F" : "RGBA16F", maxErr,
                    limit, maxErr <= limit ? "PASS" : "FAIL");
        if (maxErr > limit) rc = 1;
        if (edge.x() >= 0) {
            const auto *l = reinterpret_cast<const quint16 *>(file.constScanLine(edge.y())) + size_t(edge.x()) * 4;
            const float *g = f.rgba.data()
                             + (size_t(edge.y() - info.box.y()) * info.box.width() + (edge.x() - info.box.x())) * 4;
            double e = 0;
            for (int i = 0; i < 4; ++i) e = std::max(e, std::fabs(double(g[i]) * 65535.0 - l[i]));
            const double lim = isFloat ? 1.0 : 32.5;
            std::printf("G.5(a) edge texel (%d,%d) file=[%u %u %u %u] gpu %s=[%.2f %.2f %.2f %.2f] error %.3f LSB16 (limit %.1f) %s\n",
                        edge.x(), edge.y(), l[0], l[1], l[2], l[3], isFloat ? "RGBA32F" : "RGBA16F", g[0] * 65535.0,
                        g[1] * 65535.0, g[2] * 65535.0, g[3] * 65535.0, e, lim, e <= lim ? "PASS" : "FAIL");
            if (e > lim) rc = 1;
        } else if (isFloat) {
            std::printf("G.5(a) FAIL no partially covered texel found in %s_albedo\n", qPrintable(info.source));
            rc = 1;
        }
    }

    // ---- (b) three thermal LUT entries: GPU texture value x peak_linear against the file ----
    {
        const QImage lut = fileOf(assets, "thermal_lut");
        OfflineRenderer r(engine, QUrl("qrc:/qml/RoundTrip.qml"), lut.size(), OfflineRenderer::Float, {{"testImage", "asset:lut"}});
        if (!r.ok()) return 3;
        const FloatFrame f = r.render();
        if (!f.valid() || lut.isNull()) return 3;
        const QImage wide = lut.convertToFormat(QImage::Format_RGBX64);
        const auto *l = reinterpret_cast<const quint16 *>(wide.constScanLine(0));
        for (int x : {0, lut.width() / 3, lut.width() - 1}) {
            double worst = 0, want[3], got[3];
            for (int c = 0; c < 3; ++c) {
                want[c] = double(l[x * 4 + c]) / 65535.0 * assets.lutPeak();
                got[c] = double(f.rgba[size_t(x) * 4 + c]) * assets.lutPeak();
                worst = std::max(worst, std::fabs(got[c] - want[c]) / std::max(want[c], 1e-6));
            }
            std::printf("G.5(b) thermal LUT entry %4d: file x peak=[%.5f %.5f %.5f] gpu=[%.5f %.5f %.5f] relative error %.2e (limit 1e-3) %s\n",
                        x, want[0], want[1], want[2], got[0], got[1], got[2], worst, worst <= 1e-3 ? "PASS" : "FAIL");
            if (worst > 1e-3) rc = 1;
        }
    }

    // ---- Upscale factors, from the manifest ----
    double maxUp = 0;
    QString worstId;
    int n = 0;
    for (const QString &plate : ptm::Assets::spriteNames() + QStringList{"sky", "pad"}) {
        const QJsonObject e = assets.entry(ptm::Assets::sourceOf(plate) + "_albedo");
        const double u = e.value("upscale_factor").toDouble();
        ++n;
        if (u > maxUp) { maxUp = u; worstId = e.value("id").toString(); }
    }
    std::printf("G.5 upscale factors: %d plates, largest %.3f (%s), limit 2.0 %s\n", n, maxUp, qPrintable(worstId),
                maxUp <= 2.0 ? "PASS" : "FAIL");
    if (maxUp > 2.0) rc = 1;
    std::printf(rc ? "G.5 self-check FAILED\n" : "OK G.5 self-check\n");
    return rc;
}

int idleMatch(QQmlEngine *engine, const ptm::Assets &assets, Sequence *seq)
{
    if (!assets.has("dormant.albedo")) {
        std::printf("idle match FAIL: P01_pad_dormant was not loaded\n");
        return 1;
    }
    seq->setTick(0);
    const QImage ref = assets.image("dormant.albedo"), sky = assets.image("sky.albedo");
    OfflineRenderer r(engine, QUrl("qrc:/qml/OfflineFrame.qml"), ref.size(), OfflineRenderer::Half, {{"fx", false}});
    if (!r.ok()) return 3;
    r.setProperty("encoding", 2);
    const FloatFrame f = r.render();
    if (!f.valid()) return 3;
    // Overlap region: where P01 has coverage. Elsewhere both show the same sky plate.
    std::vector<float> de;
    de.reserve(size_t(ref.width()) * ref.height());
    double sum = 0;
    for (int y = 0; y < ref.height(); ++y) {
        const auto *p = reinterpret_cast<const float *>(ref.constScanLine(y));
        const auto *s = reinterpret_cast<const float *>(sky.constScanLine(y));
        const float *g = f.rgba.data() + size_t(y) * ref.width() * 4;
        for (int x = 0; x < ref.width(); ++x) {
            const float a = p[x * 4 + 3];
            if (a <= 0.0f) continue;
            float want[3];
            for (int c = 0; c < 3; ++c) want[c] = p[x * 4 + c] + s[x * 4 + c] * (1.0f - a);
            double l1[3], l2[3];
            toLab(want, l1);
            toLab(g + x * 4, l2);
            const double d = deltaE2000(l1, l2);
            de.push_back(float(d));
            sum += d;
        }
    }
    if (de.empty()) return 1;
    const double mean = sum / double(de.size());
    const size_t k = size_t(double(de.size() - 1) * 0.99);
    std::nth_element(de.begin(), de.begin() + k, de.end());
    const double p99 = de[k];
    const double worst = *std::max_element(de.begin(), de.end());
    const bool pass = mean <= 2.0 && p99 <= 5.0;
    std::printf("idle match: P02 + P03 (closed), relighting off, against P01_pad_dormant over %zu pixels: "
                "mean dE2000 %.3f (limit 2), 99th percentile %.3f (limit 5), worst %.3f %s\n",
                de.size(), mean, p99, worst, pass ? "PASS" : "FAIL");
    return pass ? 0 : 1;
}

int relight(QQmlEngine *engine, const ptm::Assets &assets, Sequence *seq, int tick)
{
    // The widget's draw list alone, scene-linear, before bloom and tone mapping.
    const QImage hmm = assets.image("pad.hmm");
    OfflineRenderer r(engine, QUrl("qrc:/qml/OfflineFrame.qml"), hmm.size(), OfflineRenderer::Half,
                      {{"fx", false}, {"bloomOverride", 0.0}});
    if (!r.ok()) return 3;
    r.setProperty("encoding", 2);
    seq->setTick(0);
    const FloatFrame idle = r.render();
    seq->setTick(tick);
    const FloatFrame lit = r.render();
    if (!idle.valid() || !lit.valid()) return 3;
    const auto lum = [](const float *p) { return 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]; };
    int rc = 0;
    for (int id : {1, 2}) {
        double peak = 0, sum = 0, idleSum = 0, chroma[3] = {0, 0, 0};
        int px = 0, py = 0;
        size_t n = 0;
        for (int y = 0; y < hmm.height(); ++y) {
            const auto *m = reinterpret_cast<const qfloat16 *>(hmm.constScanLine(y));
            for (int x = 0; x < hmm.width(); ++x) {
                if (int(std::lround(float(m[x * 4 + 2]))) != id) continue;
                const float *p = lit.rgba.data() + (size_t(y) * hmm.width() + x) * 4;
                const double v = lum(p);
                if (v > peak) { peak = v; std::copy_n(p, 3, chroma); px = x; py = y; }
                sum += v;
                idleSum += lum(idle.rgba.data() + (size_t(y) * hmm.width() + x) * 4);
                ++n;
            }
        }
        if (!n) { std::printf("relight FAIL: no pixels with material id %d\n", id); rc = 1; continue; }
        const bool need = id == 1;      // the wet-puddle streak must exceed 1.0 linear (G.7)
        const bool pass = !need || peak > 1.0;
        std::printf("relight tick %d, material %d (%s): %zu pixels, idle mean %.4f, lit mean %.4f, lit peak %.3f rgb=[%.3f %.3f %.3f] at (%d,%d)%s\n",
                    tick, id, id == 1 ? "water film" : "dry concrete", n, idleSum / double(n), sum / double(n), peak, chroma[0],
                    chroma[1], chroma[2], px, py, need ? (pass ? " (> 1.0 linear) PASS" : " (> 1.0 linear) FAIL") : "");
        if (!pass) rc = 1;
    }
    return rc;
}

// Offline cue trace. The scene models are stepped one tick at a time and the
// tick at which each cue's visible state begins is read from the state itself
// (not from the cue's own tick), then compared with the cue table.
int cueTrace(const SceneBridge &scene, Sequence *seq)
{
    const ptm::Timeline &t = seq->timeline();
    const int end = t.endTick();
    // Onset of a change: the last tick before `changed` first holds.
    const auto onset = [end](const std::function<bool(int)> &changed) {
        for (int k = 0; k <= end; ++k)
            if (changed(k)) return k - 1;
        return -1000000;
    };
    struct Row { const char *id; const char *what; int seen; bool observable; };
    const double a0 = scene.lid().angleAt(0);
    int peakTick = 0;
    for (int k = 0; k <= end; ++k) {
        if (scene.lid().angleAt(k) > scene.lid().angleAt(peakTick) + 1e-9) peakTick = k;
        if (scene.lid().angleAt(k) < scene.lid().angleAt(peakTick) - 1e-6) break;   // stop at the first descent
    }
    int firstSabot = -1000000;
    for (int k = 0; k <= end && firstSabot < 0; ++k)
        for (int s = 0; s < scene.sabots().count(); ++s)
            if (scene.sabots().at(s, k).visible && scene.sabots().at(s, k).opacity > 0) { firstSabot = k - 1; break; }
    const QList<Row> rows = {
        {"C00", "sequence clock origin (tick 0 is the commit)", 0, true},
        {"C01", "trigger opacity leaves 1", onset([&](int k) { return t.value("opacity", k) < 1.0; }), true},
        {"C02", "hydraulics gain leaves 0", onset([&](int k) { return t.value("gain", k) > 0.0; }), true},
        {"C03", "lid unlatch: a hold, the lid model does not move before C04", 0, false},
        {"C04", "lid angle leaves the closed pose", onset([&](int k) { return scene.lid().angleAt(k) > a0 + 1e-9; }), true},
        {"C05", "lid angle reaches its peak", peakTick, true},
        {"C06", "hull appears and moves", onset([&](int k) { const auto h = scene.hull().at(k); return h.visible && h.velocityPxS > 0; }), true},
        {"C07", "first sabot strip visible", firstSabot, true},
        {"C08", "collar occlusion leaves 1", onset([&](int k) { return scene.hull().at(k).visible && scene.hull().at(k).occlusion < 1.0; }), true},
    };
    int rc = 0;
    for (const Row &r : rows) {
        const ptm::Cue *cue = nullptr;
        for (const ptm::Cue &c : t.cues())
            if (c.id == QLatin1String(r.id)) cue = &c;
        if (!cue) { std::printf("cue trace %s: FAIL not in the cue table\n", r.id); rc = 1; continue; }
        if (!r.observable) {
            std::printf("cue trace %s %-22s cue tick %4d tol %d: no state to observe (%s)\n", r.id, qPrintable(cue->name), cue->tick,
                        cue->tolTicks, r.what);
            continue;
        }
        const int err = r.seen - cue->tick;
        const bool pass = std::abs(err) <= cue->tolTicks;
        std::printf("cue trace %s %-22s cue tick %4d tol %d: observed tick %4d (%+d) %s  [%s]\n", r.id, qPrintable(cue->name),
                    cue->tick, cue->tolTicks, r.seen, err, pass ? "PASS" : "FAIL", r.what);
        if (!pass) rc = 1;
    }
    return rc;
}

// Gate G.4, runtime half. For each receiver the emitter is moved onto the
// receiver's own line of sight, behind it, and the receiver's camera-facing
// interior is compared with the same frame unlit. Only rim light and the
// apron bounce may reach it: the mean may rise by at most 10 %.
int backlit(QQmlEngine *engine, const ptm::Assets &assets, Sequence *seq, SceneBridge *scene, int tick)
{
    const QImage hmm = assets.image("pad.hmm"), nra = assets.image("pad.nra");
    OfflineRenderer r(engine, QUrl("qrc:/qml/OfflineFrame.qml"), hmm.size(), OfflineRenderer::Half,
                      {{"fx", false}, {"bloomOverride", 0.0}});
    if (!r.ok()) return 3;
    r.setProperty("encoding", 2);
    seq->setTick(tick);
    const ptm::Camera &cam = scene->camera();
    const double radius = scene->frame().value("emitter").value<QVector4D>().w();   // the emitter's own radius at this tick
    const auto lum = [](const float *p) { return 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]; };
    const auto height = [&hmm](int x, int y) {
        return double(float(reinterpret_cast<const qfloat16 *>(hmm.constScanLine(y))[x * 4]));
    };
    const auto matid = [&hmm](int x, int y) {
        return int(std::lround(float(reinterpret_cast<const qfloat16 *>(hmm.constScanLine(y))[x * 4 + 2])));
    };
    // Receivers as boxes on the 3840 x 2160 canvas. On the pad plate the
    // interior is every raised, shaded pixel in the box (not sky, water or
    // flat concrete). For the moving lid, project the alpha mask into
    // the same test box so we never count terrain behind the sprite.
    const auto lidPose = scene->lid().pose(tick);
    const QRectF lidBox = assets.plate("lid_open").box;
    const QImage lidAlpha = assets.image("lid_open.albedo");
    struct Receiver { const char *name; QRect box; bool plate; };
    const double sx = hmm.width() / 3840.0, sy = hmm.height() / 2160.0;
    const QList<Receiver> receivers = {
        {"mast (left)", QRect(20, 80, 160, 900), true},      // above the open lid, which now swings over it
        {"mast (right)", QRect(3660, 80, 180, 1240), true},
        {"treeline", QRect(2800, 960, 800, 200), true},
        {"vent dome", QRect(2340, 1640, 140, 120), true},
        {"open lid", QRect(250, 1250, 450, 320), false},
    };
    std::printf("backlit: treeline bound %.1f m ahead of the camera\n", scene->treelineAheadM());
    scene->setLightOverride(true, {0, 0, 1}, 0.0);
    const FloatFrame dark = r.render();
    if (!dark.valid()) return 3;
    int rc = 0;
    for (const Receiver &rv : receivers) {
        const QRect b(int(rv.box.x() * sx), int(rv.box.y() * sy), int(rv.box.width() * sx), int(rv.box.height() * sy));
        // Camera-facing interior: on the pad plate, the pixels of the box's
        // commonest raised material whose normal is within 30 degrees of the
        // line back to the viewer. Rims, top faces and neighbouring objects are left out:
        // those may be lit from behind.
        std::vector<std::pair<int, int>> px;
        int common = 3;
        if (rv.plate) {
            int count[11] = {0};
            for (int y = b.top(); y <= b.bottom(); ++y)
                for (int x = b.left(); x <= b.right(); ++x) {
                    const int id = matid(x, y);
                    if (id >= 3 && id <= 10 && height(x, y) >= 0.3) ++count[id];
                }
            common = int(std::max_element(count + 3, count + 11) - count);
        }
        for (int y = b.top(); y <= b.bottom(); ++y)
            for (int x = b.left(); x <= b.right(); ++x) {
                if (rv.plate) {
                    const auto *n = reinterpret_cast<const qfloat16 *>(nra.constScanLine(y)) + x * 4;
                    const double nx = float(n[0]), ny = float(n[1]);
                    if (matid(x, y) != common || height(x, y) < 0.3) continue;
                    // Facing the viewer along this pixel's own line of sight
                    // (the masts stand 40 degrees off the optical axis).
                    const ptm::V3 N{nx, -ny, -std::sqrt(std::max(0.0, 1.0 - nx * nx - ny * ny))};
                    const ptm::V3 ray{(x + 0.5) / sx - cam.principal().x(), (y + 0.5) / sy - cam.principal().y(), cam.focalPx()};
                    if (-N.dot(ray) / std::sqrt(ray.dot(ray)) < 0.866) continue;
                } else {
                    const QPointF uv = lidPose.openPlate.map({(x + 0.5) / sx, (y + 0.5) / sy}) - lidBox.topLeft();
                    const int u = int(std::floor(uv.x() * lidAlpha.width() / lidBox.width()));
                    const int v = int(std::floor(uv.y() * lidAlpha.height() / lidBox.height()));
                    if (lidPose.wOpen < 1 || !lidAlpha.valid(u, v) || lidAlpha.pixelColor(u, v).alphaF() < 0.999f)
                        continue;
                }
                px.emplace_back(x, y);
            }
        if (px.empty()) { std::printf("backlit %s: FAIL no interior pixels\n", rv.name); rc = 1; continue; }
        const auto &mid = px[px.size() / 2];
        const QPointF c(mid.first / sx, mid.second / sy);
        ptm::V3 at = rv.plate ? cam.onHeight(c, height(mid.first, mid.second))
                              : cam.onDepth(c, scene->lid().pivot().z);     // the open lid stands over its hinge
        // Foliage is bounded to the treeline's distance, as pad.frag bounds it.
        if (rv.plate && common == 8 && scene->treelineAheadM() > 0 && (at.z > scene->treelineAheadM() || at.z <= 0))
            at = cam.onDepth(c, scene->treelineAheadM());
        const ptm::V3 p = cam.toCam(at);
        const double dist = std::sqrt(p.dot(p));
        // Behind it on the same line of sight. "Behind" has to hold for the
        // whole receiver, so the light stands off by twice the receiver's
        // half-extent across the line of sight (a mast is 30 m tall), and
        // never closer than its own radius plus 2 m.
        double hLo = 1e9, hHi = -1e9;
        if (rv.plate)
            for (size_t i = 0; i < px.size(); i += 5) {
                const double h = height(px[i].first, px[i].second);
                hLo = std::min(hLo, h); hHi = std::max(hHi, h);
            }
        else { hLo = 0; hHi = 2 * 3.8; }
        const double across = std::max(0.5 * (hHi - hLo), 0.5 * rv.box.width() * dist / cam.focalPx());
        // The interior is every facet within 30 degrees of facing the viewer.
        // For the whole light to be behind each of them, the sphere must lie
        // below the facet's horizon even for the most tilted facet at the
        // receiver's edge: asin(radius / off) <= 60 deg - atan(across / off).
        double off = std::max(radius + 2.0, 2.0 * across);
        while (off < 400.0 && std::asin(std::min(radius / off, 1.0)) > M_PI / 3.0 - std::atan(across / off) - 0.035) off += 0.5;
        const ptm::V3 behind = p * ((dist + off) / dist);
        if (rv.plate && qEnvironmentVariableIsSet("PTM_BACKLIT_DEBUG")) {
            std::vector<double> ds;
            for (size_t i = 0; i < px.size(); i += 7) {
                const ptm::V3 q = cam.toCam(cam.onHeight(QPointF(px[i].first / sx, px[i].second / sy), height(px[i].first, px[i].second)));
                ds.push_back(std::sqrt(q.dot(q)));
            }
            std::sort(ds.begin(), ds.end());
            std::printf("  %s: per-pixel distance min %.1f, p10 %.1f, median %.1f, p90 %.1f, max %.1f m; camera height %.2f m\n", rv.name,
                        ds.front(), ds[ds.size() / 10], ds[ds.size() / 2], ds[ds.size() * 9 / 10], ds.back(), cam.position().y);
        }
        const auto mean = [&](const FloatFrame &f) {
            double sum = 0;
            for (const auto &q : px) sum += lum(f.rgba.data() + (size_t(q.second) * hmm.width() + q.first) * 4);
            return sum / double(px.size());
        };
        scene->setLightOverride(true, behind, 1.0, false);
        const FloatFrame direct = r.render();
        scene->setLightOverride(true, behind, 1.0, true);
        const FloatFrame lit = r.render();
        if (!lit.valid() || !direct.valid()) return 3;
        if (qEnvironmentVariableIsSet("PTM_BACKLIT_DEBUG")) {
            const QString dir = qEnvironmentVariable("PTM_BACKLIT_DEBUG");
            lit.writeExr(dir + "/backlit_" + QString(rv.name).remove(' ').remove('(').remove(')') + ".exr");
            dark.writeExr(dir + "/backlit_dark.exr");
        }
        if (rv.plate && qEnvironmentVariableIsSet("PTM_BACKLIT_DEBUG")) {
            std::vector<std::pair<double, size_t>> gain;
            double total = 0;
            for (size_t i = 0; i < px.size(); ++i) {
                const size_t o = (size_t(px[i].second) * hmm.width() + px[i].first) * 4;
                const double g = lum(lit.rgba.data() + o) - lum(dark.rgba.data() + o);
                gain.emplace_back(g, i); total += g;
            }
            std::sort(gain.rbegin(), gain.rend());
            double acc = 0; size_t k = 0;
            while (k < gain.size() && acc < 0.9 * total) acc += gain[k++].first;
            std::printf("  %s: 90 %% of the brightening comes from %zu of %zu pixels\n", rv.name, k, px.size());
            for (size_t j = 0; j < std::min<size_t>(6, gain.size()); ++j) {
                const auto &q = px[gain[j].second];
                const auto *n = reinterpret_cast<const qfloat16 *>(nra.constScanLine(q.second)) + q.first * 4;
                const double h = height(q.first, q.second);
                const ptm::V3 P = cam.toCam(cam.onHeight(QPointF((q.first + 0.5) / sx, (q.second + 0.5) / sy), h));
                const double nx = float(n[0]), ny = float(n[1]), nz = std::sqrt(std::max(0.0, 1 - nx * nx - ny * ny));
                const ptm::V3 N{nx, -ny, -nz};
                ptm::V3 L = behind - P; const double d = std::sqrt(L.dot(L)); L = L * (1.0 / d);
                std::printf("    px %d,%d gain %.4f (dark %.4f) n=(%.2f,%.2f) rough %.2f h=%.2f m, P=(%.1f,%.1f,%.1f), light at %.1f m, N.L %.3f\n", q.first, q.second,
                            gain[j].first, lum(dark.rgba.data() + (size_t(q.second) * hmm.width() + q.first) * 4), nx, ny, double(float(n[2])), h, P.x, P.y, P.z, d, N.dot(L));
            }
        }
        const double m0 = mean(dark), m1 = mean(direct), m2 = mean(lit);
        const double rise = m0 > 0 ? (m2 - m0) / m0 : 1e9;
        const bool pass = rise <= 0.10;
        std::printf("backlit tick %d, %-14s material %d, %zu interior pixels, receiver %.1f m from the camera, light (radius %.1f m) %.1f m: unlit mean %.4f, "
                    "direct term alone %+.2f %%, with the apron bounce %+.2f %% (limit 10 %%) %s\n", tick, rv.name, common, px.size(), dist,
                    radius, dist + off, m0, m0 > 0 ? (m1 - m0) / m0 * 100.0 : 0.0, rise * 100.0, pass ? "PASS" : "FAIL");
        if (!pass) rc = 1;
    }
    scene->setLightOverride(false);
    return rc;
}

int lidBlend(QQmlEngine *engine, Sequence *seq, int fromTick, int toTick)
{
    const ptm::Anchors &a = seq->timeline().anchors();
    OfflineRenderer r(engine, QUrl("qrc:/qml/OfflineFrame.qml"), QSize(a.widthPx / 2, a.heightPx / 2), OfflineRenderer::Half,
                      {{"fx", false}, {"only", "lid"}});
    if (!r.ok()) return 3;
    r.setProperty("encoding", 2);
    std::vector<double> lum;
    for (int t = fromTick; t <= toTick; ++t) {
        seq->setTick(t);
        const FloatFrame f = r.render();
        if (!f.valid()) return 3;
        lum.push_back(f.luminanceSum());
    }
    // Two figures. "step" is the plain tick-to-tick change, which includes
    // the lid's real change of projected area as it swings. "pop" is the
    // departure from a smooth course (second difference): what a plate swap
    // that does not match would show as.
    double step = 0, pop = 0, peak = 0;
    int stepAt = fromTick, popAt = fromTick;
    for (double v : lum) peak = std::max(peak, v);
    const double floor = 0.02 * peak;
    for (size_t i = 1; i < lum.size(); ++i) {
        const double d = std::fabs(lum[i] - lum[i - 1]) / std::max(std::max(lum[i], lum[i - 1]), floor);
        if (d > step) { step = d; stepAt = fromTick + int(i); }
        if (i + 1 < lum.size()) {
            const double c = std::fabs(lum[i + 1] - 2 * lum[i] + lum[i - 1]) / std::max(lum[i], floor);
            if (c > pop) { pop = c; popAt = fromTick + int(i); }
        }
    }
    const bool pass = pop <= 0.05;
    std::printf("lid blend: ticks %d..%d, lid plates only: largest pop (second difference) %.2f %% at tick %d (limit 5 %%) %s; "
                "largest plain tick-to-tick change %.2f %% at tick %d (includes the change of projected area)\n",
                fromTick, toTick, pop * 100.0, popAt, pass ? "PASS" : "FAIL", step * 100.0, stepAt);
    return pass ? 0 : 1;
}

} // namespace selfcheck
