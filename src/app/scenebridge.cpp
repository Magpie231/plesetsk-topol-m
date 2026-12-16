#include "scenebridge.h"
#include <QFloat16>
#include <QPointF>
#include <QVector3D>
#include <QVector4D>
#include <cmath>

using namespace ptm;

namespace {

// Look constants, calibrated against the reference frames in WO-016
// (qa/phase07/REPORT.md). Each can be overridden with --tune for calibration.
constexpr double kLightGain = 130.0;       // multiplies the LUT radiance of the fireball as a light
constexpr double kLightUShift = 0.45;      // LUT offset of the light colour from the cue's kelvin
constexpr double kFireEdgeUShift = 0.2;    // LUT offset of the fireball's rim
constexpr double kFogMax = 0.12;          // never above 0.15 (CONTRACT 3.3)
constexpr double kColdU = 0.97;           // thermal LUT coordinate of cooled smoke
constexpr double kSmokeAlbedo = 0.11;      // sooty smoke, single-scattering albedo towards the camera
constexpr double kSmokeOchre = 0.55;     // 0 = neutral grey, 1 = the LUT smoke end's chromaticity
constexpr double kSmokeAmbient = 1.0;     // sky irradiance gain on the smoke
constexpr double kSmokeFireScatter = 0.05; // fireball light scattered by the smoke
constexpr double kSmokeEmissive = 3.0;    // incandescent folds
constexpr double kSmokeAlpha = 1.0;       // multiplies the plume model's slice opacity
constexpr double kSmokeSize = 1.0;        // multiplies the plume model's slice size
constexpr double kFireGain = 1.0;         // fireball radiance over the LUT value
constexpr double kFireSize = 1.9;         // drawn fireball radius over the cue's emitter radius
constexpr double kSpillGain = 0.03;       // light added over the desktop
constexpr double kFireFold = 0.60;        // depth of the cooler creases in the fireball
constexpr double kFireLobes = 0.55;       // how far the fireball's outline departs from a circle
constexpr double kFireRimU = 0.68;        // LUT coordinate at the fireball's rim (deep orange)
constexpr double kFireBodyU = 0.28;       // LUT coordinate of the fireball's body (orange-yellow)
constexpr double kSmokeCrease = 0.45;     // darkening of the folds between billows
constexpr double kSmokeRelief = 0.40;     // billow relief shading
constexpr double kSmokeLitReach = 4.0;    // m from the fire at which its light on the smoke has halved
constexpr double kSabotStageScale = 0.17; // canvas px per plate px for P07 (the plates carry no scale)

QVector4D v4(const QRectF &r) { return QVector4D(float(r.x()), float(r.y()), float(r.width()), float(r.height())); }
QVector4D v4(const QList<double> &l) { return QVector4D(float(l[0]), float(l[1]), float(l[2]), float(l[3])); }
QVector4D v4(const QVector3D &v, double w) { return QVector4D(v, float(w)); }

double smooth(double a, double b, double x)
{
    const double t = std::clamp((x - a) / (b - a), 0.0, 1.0);
    return t * t * (3 - 2 * t);
}

// Bounding box, in canvas pixels, of a plate rectangle seen through the
// inverse of `outToPlate`.
QRectF outputBox(const M3 &outToPlate, const QRectF &plateBox, const QSizeF &canvas, double pad = 3)
{
    const M3 inv = outToPlate.inverted();
    double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const QPointF &p : {plateBox.topLeft(), plateBox.topRight(), plateBox.bottomLeft(), plateBox.bottomRight()}) {
        const V3 q = inv * V3{p.x(), p.y(), 1};
        if (q.z == 0) continue;
        const double x = q.x / q.z, y = q.y / q.z;
        if (!std::isfinite(x) || !std::isfinite(y)) continue;
        x0 = std::min(x0, x); x1 = std::max(x1, x);
        y0 = std::min(y0, y); y1 = std::max(y1, y);
    }
    QRectF r = QRectF(QPointF(x0 - pad, y0 - pad), QPointF(x1 + pad, y1 + pad))
                   .intersected(QRectF(QPointF(-canvas.width(), -canvas.height()), canvas * 3));
    return r.isValid() ? r : QRectF(0, 0, 1, 1);
}

} // namespace

QMatrix4x4 SceneBridge::mat(const M3 &m, bool homography)
{
    const QList<double> l = homography ? m.toList() : QList<double>(m.m.begin(), m.m.end());
    return QMatrix4x4(float(l[0]), float(l[1]), float(l[2]), 0, float(l[3]), float(l[4]), float(l[5]), 0,
                      float(l[6]), float(l[7]), float(l[8]), 0, 0, 0, 0, 1);
}

void SceneBridge::setLightOverride(bool on, const V3 &posCam, double intensity, bool bounce)
{
    m_bounce = bounce || !on;
    m_lightOverride = on;
    m_lightOverridePos = posCam;
    m_lightOverrideIntensity = intensity;
    updateFrame();
}

double SceneBridge::tune(const char *name, double fallback) const
{
    return m_opt.tune.value(QLatin1String(name), fallback);
}

SceneBridge::SceneBridge(Sequence *seq, const Assets *assets, const Options &opt, QObject *parent)
    : QObject(parent), m_seq(seq), m_assets(assets), m_opt(opt), m_cam(seq->timeline().anchors())
{
    const Timeline &t = seq->timeline();
    const Anchors &a = t.anchors();
    // Plate measurements come from the loaded assets; the fall-backs are the
    // Phase 3 plates' values, so the maths also runs in a checkout without assets.
    QRectF lidBox(991, 1613, 1349, 337), edgeBox(1865, 462, 105, 1317), hullBox(927, 71, 305, 3698);
    if (ready()) {
        lidBox = m_assets->plate("lid_closed").box.adjusted(2, 2, -2, -2);
        edgeBox = m_assets->plate("lid_edge").box.adjusted(2, 2, -2, -2);
        hullBox = m_assets->plate("hull").box.adjusted(2, 2, -2, -2);
    }
    m_lid = Lid(t, m_cam, lidBox.center(), lidBox.width() * 0.5, edgeBox);
    if (ready()) m_lid.setOpenPlateBox(QRectF(m_assets->plate("lid_open").box));
    m_hull = Hull(t, hullBox.height());
    m_sabots = Sabots(t, m_hull);
    m_plume = Plume(t, m_cam, ready() ? m_assets->flipbookCells() : 24);

    // Trigger placement: the housing fills A05, centred.
    const QRectF a05(a.hoverTrigger.x() * a.widthPx, a.hoverTrigger.y() * a.heightPx, a.hoverTrigger.width() * a.widthPx,
                     a.hoverTrigger.height() * a.heightPx);
    QRectF housing(1313, 521, 1161, 1409);
    double s = std::min(a05.width() / housing.width(), a05.height() / housing.height());
    if (ready()) {
        housing = m_assets->plate("housing").box.adjusted(2, 2, -2, -2);
        s = m_assets->plate("housing").scale;
    }
    m_place = M3::translation(a05.center().x(), a05.center().y()) * M3::scaling(s, s)
              * M3::translation(-housing.center().x(), -housing.center().y());

    buildStage();
    connect(seq, &Sequence::tickChanged, this, [this] {
        const qint64 t0 = Sequence::nowNs();
        updateFrame();
        if (m_machine.state() == TriggerMachine::Launching) updateTrigger();
        const qint64 ns = Sequence::nowNs() - t0;
        m_costSumNs += ns;
        ++m_cost.ticks;
        m_cost.meanMs = double(m_costSumNs) * 1e-6 / m_cost.ticks;
        if (double(ns) * 1e-6 > m_cost.maxMs) { m_cost.maxMs = double(ns) * 1e-6; m_cost.maxTick = m_seq->tick(); }
    });
    connect(seq, &Sequence::runningChanged, this, [this] {
        if (!m_seq->running()) {
            m_machine.sequenceEnded(Sequence::nowNs() * 1e-9);
            m_animTimer.start();
        }
    });
    m_animTimer.setInterval(4);
    m_animTimer.setTimerType(Qt::PreciseTimer);
    connect(&m_animTimer, &QTimer::timeout, this, &SceneBridge::animate);
    connect(&m_idleTimer, &QTimer::timeout, this, [this] {
        const double hz = m_opt.idleHz;
        const double now = std::floor(std::fmod(Sequence::nowNs() * 1e-9, 4096.0) * hz) / hz;
        if (now != m_idleTime) { m_idleTime = now; emit idleTimeChanged(); }
    });
    if (m_opt.fixedIdleTime >= 0) m_idleTime = m_opt.fixedIdleTime;
    updateFrame();
    updateTrigger();
}

void SceneBridge::startIdleClock()
{
    if (!m_opt.microLife || m_opt.fixedIdleTime >= 0 || !ready()) return;
    m_idleTimer.start(int(std::lround(1000.0 / m_opt.idleHz)));
}

void SceneBridge::buildStage()
{
    const Anchors &a = m_seq->timeline().anchors();
    QVariantMap s;
    s["canvas"] = QSizeF(a.widthPx, a.heightPx);
    s["cam"] = QVector4D(float(m_cam.focalPx()), float(m_cam.principal().x()), float(m_cam.principal().y()),
                         float(m_cam.position().y));
    s["pitch"] = QPointF(std::cos(m_cam.pitchUp()), std::sin(m_cam.pitchUp()));
    const QVariantMap rim = a.raw.value("A03_collar_rim").toMap();
    const QVariantList c = rim.value("center").toList();
    s["collar"] = QVector4D(float(c.value(0).toDouble() * a.widthPx), float(c.value(1).toDouble() * a.heightPx),
                            float(rim.value("rx_px").toDouble()), float(rim.value("ry_px").toDouble()));
    s["vignette"] = QVector4D(0.10f, 0.16f, 0.07f, m_opt.vignette ? 1.0f : 0.0f);
    s["coldU"] = tune("coldU", kColdU);
    QVariantMap rects;
    QVector3D apron(0.3f, 0.3f, 0.3f), skyTop(1, 1, 1), skyHorizon(1, 1, 1), smoke(tune("smokeAlbedo", kSmokeAlbedo), tune("smokeAlbedo", kSmokeAlbedo), tune("smokeAlbedo", kSmokeAlbedo));
    if (ready()) {
        for (const QString &n : Assets::spriteNames() + QStringList{"pad", "sky", "housing_clear"})
            if (m_assets->has(n + ".albedo"))
            rects[n] = v4(QRectF(m_assets->plate(n).box));
        s["lutPeak"] = m_assets->lutPeak();
        s["grid"] = QSizeF(m_assets->flipbookGrid());
        s["cells"] = m_assets->flipbookCells();
        // Mean straight colour of the dry concrete, for the sprites' bounce term.
        const QImage alb = m_assets->image("pad.albedo"), hmm = m_assets->image("pad.hmm");
        double sum[3] = {0, 0, 0};
        int n = 0;
        for (int y = 0; y < alb.height(); y += 16) {
            const auto *p = reinterpret_cast<const float *>(alb.constScanLine(y));
            const auto *m = reinterpret_cast<const qfloat16 *>(hmm.constScanLine(y));
            for (int x = 0; x < alb.width(); x += 16)
                if (std::lround(float(m[x * 4 + 2])) == 2 && p[x * 4 + 3] > 0.99f) {
                    for (int k = 0; k < 3; ++k) sum[k] += p[x * 4 + k];
                    ++n;
                }
        }
        if (n) apron = QVector3D(float(sum[0] / n), float(sum[1] / n), float(sum[2] / n));
        // Where the treeline stands: directly behind the apron. The apron's
        // back edge is the highest concrete or water pixel (material 1 or 2)
        // in each column, taken to the ground; the trees begin there.
        {
            const QImage h = m_assets->image("pad.hmm");
            std::vector<double> ahead;
            for (int x = h.width() / 8; x < h.width() * 7 / 8; x += 16) {
                for (int y = 0; y < h.height(); ++y) {
                    const int id = int(std::lround(float(reinterpret_cast<const qfloat16 *>(h.constScanLine(y))[x * 4 + 2])));
                    if (id != 1 && id != 2) continue;
                    const V3 g = m_cam.onHeight(QPointF((x + 0.5) * double(a.widthPx) / h.width(), y * double(a.heightPx) / h.height()), 0.0);
                    if (g.z > 1.0 && g.z < 400.0) ahead.push_back(g.z);
                    break;
                }
            }
            if (!ahead.empty()) {
                std::sort(ahead.begin(), ahead.end());
                m_treeZ = ahead[ahead.size() * 9 / 10];      // the edge runs square to the view; ignore stray near columns
            }
        }
        // Overcast sky radiance from P00_sky: the top eighth of the plate for
        // the zenith, a band just above the horizon for the low sky.
        const QImage skyImg = m_assets->image("sky.albedo");
        const auto band = [&skyImg](double y0, double y1) {
            double s[3] = {0, 0, 0};
            int count = 0;
            for (int y = int(y0 * skyImg.height()); y < int(y1 * skyImg.height()); y += 8) {
                const auto *p = reinterpret_cast<const float *>(skyImg.constScanLine(y));
                for (int x = 0; x < skyImg.width(); x += 8, ++count)
                    for (int k = 0; k < 3; ++k) s[k] += p[x * 4 + k];
            }
            return count ? QVector3D(float(s[0] / count), float(s[1] / count), float(s[2] / count)) : QVector3D(1, 1, 1);
        };
        skyTop = band(0.02, 0.14);
        skyHorizon = band(0.42, 0.50);
        // Smoke albedo: neutral grey, leaning to the chromaticity of the LUT's smoke end.
        QVector3D chroma = m_assets->lut(tune("coldU", kColdU));
        const float y = 0.2126f * chroma.x() + 0.7152f * chroma.y() + 0.0722f * chroma.z();
        if (y > 0) chroma /= y;
        smoke = (QVector3D(1, 1, 1) * float(1 - tune("smokeOchre", kSmokeOchre)) + chroma * float(tune("smokeOchre", kSmokeOchre))) * float(tune("smokeAlbedo", kSmokeAlbedo));
    } else {
        s["lutPeak"] = 1.0;
        s["grid"] = QSizeF(6, 4);
        s["cells"] = 24;
    }
    s["rects"] = rects;
    s["apronTint"] = v4(apron, 1);
    s["skyTop"] = v4(skyTop, tune("smokeAmbient", kSmokeAmbient));
    s["skyHorizon"] = v4(skyHorizon, 1);
    s["treeZ"] = m_treeZ;
    s["smokeAlbedo"] = v4(smoke, 1);
    s["fireScatter"] = tune("smokeFireScatter", kSmokeFireScatter);
    s["emissiveGain"] = tune("smokeEmissive", kSmokeEmissive);
    s["fireGain"] = tune("fireGain", kFireGain);
    s["fireSize"] = tune("fireSize", kFireSize);
    s["fireFold"] = tune("fireFold", kFireFold);
    s["fireLobes"] = tune("fireLobes", kFireLobes);
    s["fireBodyU"] = tune("fireBodyU", kFireBodyU);
    s["smokeCrease"] = tune("smokeCrease", kSmokeCrease);
    s["smokeRelief"] = tune("smokeRelief", kSmokeRelief);
    s["spillGain"] = tune("spillGain", kSpillGain);
    m_fogColour = smoke * skyHorizon;      // thin smoke between camera and background scatters the low sky
    s["sabotCount"] = m_sabots.count();
    s["puffCount"] = Plume::kPuffs;
    s["puffFront"] = Plume::kFrontPuffs;
    m_stage = s;
}

QVariantMap SceneBridge::spriteAt(const M3 &now, const M3 &open, double weight) const
{
    return {{"h", mat(now)}, {"h0", mat(open)}, {"weight", weight}};
}

void SceneBridge::updateFrame()
{
    const Timeline &t = m_seq->timeline();
    const Anchors &a = t.anchors();
    const QSizeF canvas(a.widthPx, a.heightPx);
    const double tick = m_seq->tick(), shutter = tick - 0.5;      // 180 degree shutter: half a tick
    const QRectF none(0, 0, 1, 1);
    QVariantMap f;
    const auto plate = [this](const QString &n, const QRectF &fallback) {
        return ready() ? QRectF(m_assets->plate(n).box) : fallback;
    };

    // ---- Lid: three plates through the projective hinge ----
    {
        const LidPose p = m_lid.pose(tick), p0 = m_lid.pose(shutter);
        const double speed = std::fabs(p.angleDeg - p0.angleDeg) * 2;         // degrees per tick
        const double taps = std::clamp(std::ceil(speed * 6.0), 1.0, 8.0);
        const QRectF closedBox = plate("lid_closed", QRectF(991, 1613, 1349, 337));
        const QRectF openBox = plate("lid_open", QRectF(1436, 624, 1261, 855));
        const QRectF edgeBox = plate("lid_edge", QRectF(1865, 462, 105, 1317));
        QVariantMap closed = spriteAt(p.closedPlate, p0.closedPlate, p.wClosed);
        closed["rect"] = v4(p.wClosed > 0 ? outputBox(p.closedPlate, closedBox, canvas) : none);
        closed["plane"] = v4(p.planeClosed);
        closed["nrot"] = mat(p.normalClosed, false);
        closed["taps"] = taps;
        QVariantMap open = spriteAt(p.openPlate, p0.openPlate, p.wOpen);
        open["rect"] = v4(p.wOpen > 0 ? outputBox(p.openPlate, openBox, canvas) : none);
        open["plane"] = v4(p.planeOpen);
        open["nrot"] = mat(p.normalOpen, false);
        open["taps"] = taps;
        // The underside gets less skylight as it turns away from the sky.
        // Ease the ambient correction in after the edge transition.
        const double shade = std::clamp((p.angleDeg - m_lid.edgeOnDeg()) / 55.0, 0.0, 1.0);
        open["ambient"] = 1.0 - 0.42 * shade * shade * (3.0 - 2.0 * shade);
        QVariantMap edge = spriteAt(p.edgePlate, p0.edgePlate, p.wEdge);
        edge["rect"] = v4(p.wEdge > 0 ? outputBox(p.edgePlate, edgeBox, canvas) : none);
        edge["plane"] = v4(p.planeOpen);
        edge["nrot"] = mat(M3(), false);
        edge["taps"] = taps;
        f["lidClosed"] = closed;
        f["lidOpen"] = open;
        f["lidEdge"] = edge;
        f["lidAngle"] = p.angleDeg;
    }

    // Everything on the launch axis shares one vertical plane facing the camera.
    const V3 axisN = m_cam.worldToCam() * V3{0, 0, 1};
    const QVector4D axisPlane(float(axisN.x), float(axisN.y), float(axisN.z), float(m_plume.originWorld().z));

    // ---- Hull ----
    {
        const HullState h = m_hull.at(tick), h0 = m_hull.at(shutter);
        const QRectF box = plate("hull", QRectF(925, 69, 309, 3702));
        const QPointF nosePlate(box.center().x(), box.top() + 2);
        const auto toPlate = [&](const HullState &s) {
            return M3::translation(nosePlate.x() - s.axisXPx, nosePlate.y() - s.noseYPx);
        };
        const M3 now = toPlate(h), before = h0.visible ? toPlate(h0) : now;
        QVariantMap m = spriteAt(now, before, h.visible ? 1.0 : 0.0);
        const double blur = std::fabs(h.noseYPx - (h0.visible ? h0.noseYPx : h.noseYPx));
        m["rect"] = v4(h.visible ? outputBox(now, box, canvas, 3 + blur).intersected(QRectF(QPointF(0, 0), canvas)) : none);
        m["taps"] = std::clamp(std::ceil(blur / 1.5), 1.0, 12.0);
        m["clip"] = h.visible && h.occlusion > 0.5 ? 1.0 : 0.0;
        m["plane"] = axisPlane;
        f["hull"] = m;
    }

    // ---- Sabots ----
    {
        QVariantList list;
        for (int i = 0; i < m_sabots.count(); ++i) {
            const SabotState s = m_sabots.at(i, tick);
            SabotState s0 = m_sabots.at(i, shutter);
            if (!s0.visible) s0 = s;
            const QRectF box = plate(QString("sabot%1").arg(i + 1), QRectF(1352, 817, 1451, 756));
            // The textures are reduced by the loader; the homography works in plate pixels.
            const auto toPlate = [&](const SabotState &q) {
                const double c = std::cos(-q.angle), sn = std::sin(-q.angle);
                M3 rot;
                rot.m = {c, -sn, 0, sn, c, 0, 0, 0, 1};
                return M3::translation(box.center().x(), box.center().y())
                       * M3::scaling(1 / kSabotStageScale, 1 / (kSabotStageScale * std::max(q.facing, 0.2))) * rot
                       * M3::translation(-q.posPx.x(), -q.posPx.y());
            };
            const M3 now = toPlate(s), before = toPlate(s0);
            QVariantMap m = spriteAt(now, before, s.visible ? s.opacity : 0.0);
            const double blur = std::hypot(s.posPx.x() - s0.posPx.x(), s.posPx.y() - s0.posPx.y())
                                + std::fabs(s.angle - s0.angle) * 0.5 * box.width() * kSabotStageScale;
            m["rect"] = v4(s.visible ? outputBox(now, box, canvas, 3 + blur) : none);
            m["taps"] = std::clamp(std::ceil(blur / 1.5), 1.0, 12.0);
            m["plane"] = axisPlane;
            list << m;
        }
        f["sabots"] = list;
    }

    // ---- Emitter and plume lights, coloured only through the thermal LUT ----
    const SphereLight em = m_plume.emitter(tick);
    const double light = m_lightOverride ? m_lightOverrideIntensity : m_opt.relight ? em.intensity : 0;
    const auto colour = [this](double kelvin, double intensity) {
        if (!ready() || intensity <= 0) return QVector4D();
        // What lights the scene is the fireball's outer envelope, which is
        // cooler than its core: further along the LUT than the cue's kelvin.
        const double u = std::min(1.0, m_assets->kelvinToU(kelvin) + tune("lightUShift", kLightUShift));
        return v4(m_assets->lut(u) * float(intensity * tune("lightGain", kLightGain)), 1);
    };
    f["relight"] = light;
    f["bounce"] = m_bounce ? 1.0 : 0.0;       // 0 only in the back-lit check, to show the direct term alone
    // The cue's emitter is a sphere centred on the apron at A07, so only its
    // upper half is above ground. As a light it acts from that half's
    // centroid, 3/8 of the radius up; lit from the centre itself, the flat
    // apron would see it edge-on and receive nothing.
    const V3 up = m_cam.worldToCam() * V3{0, 1, 0};
    const V3 lightPos = m_lightOverride ? m_lightOverridePos : em.posCam + up * (0.375 * em.radiusM);
    f["emitter"] = QVector4D(float(lightPos.x), float(lightPos.y), float(lightPos.z), float(em.radiusM));
    f["emitterCol"] = colour(em.kelvin, light);
    f["emitterPx"] = m_plume.emitterPx();
    f["emitterRadiusPx"] = m_plume.emitterRadiusPx(tick);
    f["emitterU"] = ready() ? std::min(1.0, m_assets->kelvinToU(em.kelvin) + tune("fireEdgeUShift", kFireEdgeUShift)) : 0.2;
    f["fireRimU"] = tune("fireRimU", kFireRimU);
    f["emitterTint"] = ready() ? v4(m_assets->lut(m_assets->kelvinToU(em.kelvin)), 1) : QVector4D();
    f["light"] = em.intensity;
    QVariantList lp, lc;
    const QList<SphereLight> plume = m_plume.plumeLights(tick);
    for (int i = 0; i < 8; ++i) {
        if (i < plume.size() && m_opt.relight && !m_lightOverride) {
            const SphereLight &l = plume[i];
            lp << QVector4D(float(l.posCam.x), float(l.posCam.y), float(l.posCam.z), float(l.radiusM));
            lc << colour(l.kelvin, l.intensity);
        } else {
            lp << QVector4D(0, 0, 1, 0.01f);
            lc << QVector4D();
        }
    }
    f["lightPos"] = lp;
    f["lightCol"] = lc;

    // ---- Smoke ----
    {
        QVariantList list;
        const QPointF e = m_plume.emitterPx();
        for (const Puff &p : m_plume.puffs(tick)) {
            QVariantMap m;
            const double half = 0.5 * std::max(p.sizePx * tune("smokeSize", kSmokeSize), 1.0);
            m["rect"] = p.alpha > 0 ? v4(QRectF(p.posPx.x() - half, p.posPx.y() - half, 2 * half, 2 * half)) : v4(none);
            m["frame"] = p.frame;
            m["gasMotion"] = QVector4D(p.motion[0], p.motion[1], p.motion[2], p.motion[3]);
            m["rotation"] = p.rotation;
            m["alpha"] = std::min(1.0, p.alpha * tune("smokeAlpha", kSmokeAlpha));
            m["heat"] = p.heat;
            // The fire's light falls off with distance from it: the cap, high
            // above, is mostly lit by the sky.
            const double away = std::hypot(p.posPx.x() - e.x(), p.posPx.y() - e.y()) / std::max(1.0, tune("smokeLitReach", kSmokeLitReach) * a.pxPerM);
            m["lit"] = p.lit / (1.0 + away * away);
            m["seed"] = p.seed;
            // The fireball sits inside the column: light arrives from its
            // direction on screen and from behind the slice.
            const QVector3D d(float((e.x() - p.posPx.x()) / std::max(half, 1.0)),
                              float(-(e.y() - p.posPx.y()) / std::max(half, 1.0)), -0.6f);
            // Phase 7 sweep: --tune smokeLightAz=<degrees> lights every slice from
            // one screen direction instead, to show the six-way self-shadowing.
            const double az = tune("smokeLightAz", -1.0);
            const QVector3D swept(float(std::cos(az * M_PI / 180.0)), float(std::sin(az * M_PI / 180.0)), -0.6f);
            m["lightDir"] = v4((az >= 0 ? swept : d).normalized(), 0);
            list << m;
        }
        f["puffs"] = list;
        const double smoke = t.valueAt("smoke", tick);
        f["smoke"] = smoke;
        f["fogCol"] = ready() ? v4(m_fogColour, std::min(tune("fogMax", kFogMax), tune("fogMax", kFogMax) * smoke)) : QVector4D();
    }

    // ---- Optics ----
    const Shock sh = shockAt(t, tick);
    f["shock"] = QVector4D(float(m_plume.emitterPx().x()), float(m_plume.emitterPx().y()), float(sh.radiusPx), float(sh.widthPx));
    f["shockPx"] = sh.ampPx;
    f["hazePx"] = t.valueAt("haze_px", tick);
    f["haze"] = QVector4D(float(m_plume.emitterPx().x()), float(m_plume.emitterPx().y()), float(2.2 * a.pxPerM),
                          float(tick / t.tickHz()));
    f["time"] = tick / t.tickHz();
    f["axisPlane"] = axisPlane;
    m_frame = f;
    emit frameChanged();
}

void SceneBridge::updateTrigger()
{
    const Timeline &t = m_seq->timeline();
    const Anchors &a = t.anchors();
    const QSizeF canvas(a.widthPx, a.heightPx);
    double opacity = m_machine.opacity(), guard = m_machine.guardDeg(), vel = m_machine.guardDegPerS();
    bool thrown = m_machine.switchThrown();
    if (m_machine.state() == TriggerMachine::Launching)
        opacity *= t.valueAt("opacity", m_seq->running() ? m_seq->tick() : t.endTick());   // C01 fades it out
    if (m_forced) { opacity = m_forcedOpacity; guard = m_forcedGuard; thrown = m_forcedThrown; vel = 0; }

    const auto plate = [this](const QString &n, const QRectF &fallback) {
        return ready() ? QRectF(m_assets->plate(n).box) : fallback;
    };
    const M3 flat = m_place.inverted();
    const double before = guard - vel / 240.0;                    // shutter open
    const double open = smooth(0.40, 0.60, guard / TriggerMachine::kGuardOpenDeg);
    QVariantMap m;
    m["opacity"] = opacity;
    m["thrown"] = thrown;
    m["legend"] = guard / TriggerMachine::kGuardOpenDeg;
    // Thrown: the housing without its off lever (see assets.cpp) under P11.
    const bool clear = thrown && ready() && m_assets->has("housing_clear.albedo");
    QVariantMap housing = spriteAt(flat, flat, clear ? 0.0 : 1.0);
    housing["rect"] = v4(outputBox(flat, plate("housing", QRectF(1313, 521, 1161, 1409)), canvas));
    m["housing"] = housing;
    QVariantMap housingClear = housing;
    housingClear["weight"] = clear ? 1.0 : 0.0;
    m["housingClear"] = housingClear;
    QVariantMap lever = spriteAt(flat, flat, thrown ? 1.0 : 0.0);
    lever["rect"] = v4(outputBox(flat, plate("switch", QRectF(1784, 520, 169, 509)), canvas));
    m["lever"] = lever;
    const int h = a.heightPx;
    const M3 gc = guardHomography(m_cam, guard, false, m_place, h), gc0 = guardHomography(m_cam, before, false, m_place, h);
    const M3 go = guardHomography(m_cam, guard, true, m_place, h), go0 = guardHomography(m_cam, before, true, m_place, h);
    const double taps = std::clamp(std::ceil(std::fabs(vel) / 240.0 * 1.5), 1.0, 12.0);
    QVariantMap closedGuard = spriteAt(gc, gc0, 1.0 - open);
    closedGuard["rect"] = v4(open < 1 ? outputBox(gc, plate("guard_closed", QRectF(1459, 255, 773, 1194)), canvas, 8)
                                      : QRectF(0, 0, 1, 1));
    closedGuard["taps"] = taps;
    QVariantMap openGuard = spriteAt(go, go0, open);
    openGuard["rect"] = v4(open > 0 ? outputBox(go, plate("guard_open", QRectF(1533, 422, 699, 1069)), canvas, 8)
                                    : QRectF(0, 0, 1, 1));
    openGuard["taps"] = taps;
    m["guardClosed"] = closedGuard;
    m["guardOpen"] = openGuard;
    m_trigger = m;
    emit triggerChanged();
}

void SceneBridge::animate()
{
    const bool busy = m_machine.advance(Sequence::nowNs() * 1e-9);
    if (m_machine.autoClosed()) {
        m_machine.clearAutoClosed();
        if (m_clack) m_clack();                                    // the guard closes with a clack
    }
    updateTrigger();
    if (!busy) m_animTimer.stop();
}

void SceneBridge::hover(bool inside)
{
    m_machine.hover(inside, Sequence::nowNs() * 1e-9);
    m_animTimer.start();
}

void SceneBridge::click()
{
    switch (m_machine.click(Sequence::nowNs() * 1e-9)) {
    case TriggerMachine::Clack:
        if (m_clack) m_clack();
        break;
    case TriggerMachine::Commit:
        m_seq->start();                                            // C00
        break;
    case TriggerMachine::Ignored:
        break;
    }
    m_animTimer.start();
    updateTrigger();
}

void SceneBridge::forceTrigger(double opacity, double guardDeg, bool thrown)
{
    m_forced = true;
    m_forcedOpacity = opacity;
    m_forcedGuard = guardDeg;
    m_forcedThrown = thrown;
    updateTrigger();
}
