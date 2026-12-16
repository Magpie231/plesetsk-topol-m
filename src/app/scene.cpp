#include "scene.h"
#include <QVariantMap>
#include <algorithm>
#include <cmath>
#include <numbers>
#include <stdexcept>

namespace ptm {
namespace {

constexpr double kPi = std::numbers::pi;
double rad(double deg) { return deg * kPi / 180.0; }
double deg(double r) { return r * 180.0 / kPi; }
double smooth(double a, double b, double x)
{
    if (a == b) return x < a ? 0 : 1;
    const double t = std::clamp((x - a) / (b - a), 0.0, 1.0);
    return t * t * (3 - 2 * t);
}

QPointF anchorPoint(const Anchors &a, const QString &id, const QString &key)
{
    const QVariantList l = a.raw.value(id).toMap().value(key).toList();
    if (l.size() != 2) throw std::runtime_error(("anchor " + id + "." + key + " is not a point").toStdString());
    return {l[0].toDouble() * a.widthPx, l[1].toDouble() * a.heightPx};
}
double anchorNumber(const Anchors &a, const QString &id, const QString &key)
{
    return a.raw.value(id).toMap().value(key).toDouble();
}

// Deterministic generator for the seeded tables (splitmix64).
struct Rng {
    quint64 s;
    explicit Rng(quint64 seed) : s(seed * 0x9E3779B97F4A7C15ULL + 0x632BE59BD9B4E019ULL) {}
    double next()            // [0, 1)
    {
        quint64 z = (s += 0x9E3779B97F4A7C15ULL);
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
        z ^= z >> 31;
        return double(z >> 11) / double(1ULL << 53);
    }
    double range(double a, double b) { return a + (b - a) * next(); }
};

// Value of a per-cue scalar that several cues carry, interpolated linearly
// between the cues that define it and held outside them.
double scalarTrack(const Timeline &t, const QString &name, double tick)
{
    double prevTick = 0, prev = 0;
    bool have = false;
    for (const Cue &q : t.cues()) {
        const auto it = q.scalars.constFind(name);
        if (it == q.scalars.constEnd()) continue;
        if (tick <= q.tick) {
            if (!have) return *it;
            const double f = (tick - prevTick) / std::max(1.0, q.tick - prevTick);
            return prev + (*it - prev) * f;
        }
        prevTick = q.tick;
        prev = *it;
        have = true;
    }
    return prev;
}

} // namespace

double V3::length() const { return std::sqrt(dot(*this)); }
V3 V3::normalized() const
{
    const double l = length();
    return l > 0 ? *this * (1.0 / l) : *this;
}

M3 M3::rows(const V3 &a, const V3 &b, const V3 &c)
{
    M3 r;
    r.m = {a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z};
    return r;
}

M3 M3::rotation(const V3 &axis, double a)
{
    const V3 k = axis.normalized();
    const double c = std::cos(a), s = std::sin(a), v = 1 - c;
    M3 r;
    r.m = {c + k.x * k.x * v,       k.x * k.y * v - k.z * s, k.x * k.z * v + k.y * s,
           k.y * k.x * v + k.z * s, c + k.y * k.y * v,       k.y * k.z * v - k.x * s,
           k.z * k.x * v - k.y * s, k.z * k.y * v + k.x * s, c + k.z * k.z * v};
    return r;
}

M3 M3::outer(const V3 &a, const V3 &b)
{
    M3 r;
    r.m = {a.x * b.x, a.x * b.y, a.x * b.z, a.y * b.x, a.y * b.y, a.y * b.z, a.z * b.x, a.z * b.y, a.z * b.z};
    return r;
}

M3 M3::translation(double tx, double ty)
{
    M3 r;
    r.m = {1, 0, tx, 0, 1, ty, 0, 0, 1};
    return r;
}

M3 M3::scaling(double sx, double sy)
{
    M3 r;
    r.m = {sx, 0, 0, 0, sy, 0, 0, 0, 1};
    return r;
}

M3 M3::operator*(const M3 &o) const
{
    M3 r;
    for (int i = 0; i < 3; ++i)
        for (int j = 0; j < 3; ++j)
            r.m[i * 3 + j] = m[i * 3] * o.m[j] + m[i * 3 + 1] * o.m[3 + j] + m[i * 3 + 2] * o.m[6 + j];
    return r;
}

M3 M3::operator+(const M3 &o) const
{
    M3 r;
    for (int i = 0; i < 9; ++i) r.m[i] = m[i] + o.m[i];
    return r;
}

M3 M3::operator*(double s) const
{
    M3 r;
    for (int i = 0; i < 9; ++i) r.m[i] = m[i] * s;
    return r;
}

V3 M3::operator*(const V3 &v) const
{
    return {m[0] * v.x + m[1] * v.y + m[2] * v.z, m[3] * v.x + m[4] * v.y + m[5] * v.z,
            m[6] * v.x + m[7] * v.y + m[8] * v.z};
}

M3 M3::transposed() const
{
    M3 r;
    r.m = {m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]};
    return r;
}

double M3::det() const
{
    return m[0] * (m[4] * m[8] - m[5] * m[7]) - m[1] * (m[3] * m[8] - m[5] * m[6]) + m[2] * (m[3] * m[7] - m[4] * m[6]);
}

M3 M3::inverted() const
{
    const double d = det();
    if (std::fabs(d) < 1e-300) return M3();
    M3 r;
    r.m = {(m[4] * m[8] - m[5] * m[7]) / d, (m[2] * m[7] - m[1] * m[8]) / d, (m[1] * m[5] - m[2] * m[4]) / d,
           (m[5] * m[6] - m[3] * m[8]) / d, (m[0] * m[8] - m[2] * m[6]) / d, (m[2] * m[3] - m[0] * m[5]) / d,
           (m[3] * m[7] - m[4] * m[6]) / d, (m[1] * m[6] - m[0] * m[7]) / d, (m[0] * m[4] - m[1] * m[3]) / d};
    return r;
}

QPointF M3::map(const QPointF &p) const
{
    const V3 q = *this * V3{p.x(), p.y(), 1};
    return {q.x / q.z, q.y / q.z};
}

QList<double> M3::toList() const
{
    double big = 0;
    for (double v : m) big = std::max(big, std::fabs(v));
    QList<double> l;
    // A homography is defined up to scale. Keep w positive near the canvas
    // centre so the shader's divide never flips sign there.
    const double sign = (m[6] * 1920 + m[7] * 1080 + m[8]) < 0 ? -1 : 1;
    for (double v : m) l << (big > 0 ? sign * v / big : v);
    return l;
}

Camera::Camera(const Anchors &a)
{
    m_f = 0.5 * a.heightPx / std::tan(rad(a.vfovDeg) * 0.5);
    m_pp = QPointF(a.principalPoint.x() * a.widthPx, a.principalPoint.y() * a.heightPx);
    m_pitch = std::atan((a.horizonY - a.principalPoint.y()) * a.heightPx / m_f);
    m_h = a.heightM;
    const double c = std::cos(m_pitch), s = std::sin(m_pitch);
    m_c = M3::rows({1, 0, 0}, {0, -c, s}, {0, s, c});
}

M3 Camera::k() const
{
    M3 r;
    r.m = {m_f, 0, m_pp.x(), 0, m_f, m_pp.y(), 0, 0, 1};
    return r;
}

QPointF Camera::project(const V3 &world) const
{
    const V3 c = toCam(world);
    return {m_pp.x() + m_f * c.x / c.z, m_pp.y() + m_f * c.y / c.z};
}

V3 Camera::ray(const QPointF &px) const
{
    const V3 d{(px.x() - m_pp.x()) / m_f, (px.y() - m_pp.y()) / m_f, 1};
    return (m_c.transposed() * d).normalized();
}

V3 Camera::onHeight(const QPointF &px, double y) const
{
    const V3 r = ray(px);
    return position() + r * ((y - m_h) / r.y);
}

V3 Camera::onDepth(const QPointF &px, double z) const
{
    const V3 r = ray(px);
    return position() + r * (z / r.z);
}

M3 planeHomography(const Camera &cam, const M3 &R, const V3 &pivot, const V3 &planePoint, const V3 &planeNormal)
{
    const M3 C = cam.worldToCam();
    const V3 o = cam.position();
    const M3 rc = C * R * C.transposed();
    const V3 tc = C * (R * (o - pivot) + pivot - o);
    const V3 nc = C * planeNormal;
    const double d = planeNormal.dot(planePoint - o);
    const M3 K = cam.k();
    return K * (rc + M3::outer(tc, nc) * (1.0 / d)) * K.inverted();
}

// ---- Lid ---------------------------------------------------------------------

Lid::Lid(const Timeline &t, const Camera &cam, QPointF lidCentrePx, double lidHalfWidthPx, QRectF edgeRectPx)
    : m_t(&t), m_cam(cam), m_edgeRect(edgeRectPx)
{
    const Anchors &a = t.anchors();
    const QPointF ha = anchorPoint(a, "A02_lid_hinge_axis", "a");
    const QPointF hb = anchorPoint(a, "A02_lid_hinge_axis", "b");
    // Register all three plates at the midpoint in *image* space. The
    // perspective divide moves the midpoint if we average in world space.
    m_pivot = cam.onHeight((ha + hb) * 0.5, kHingeHeightM);
    m_centre = cam.onHeight(lidCentrePx, kTopHeightM);
    m_radius = lidHalfWidthPx * cam.toCam(m_centre).z / cam.focalPx();
    m_openDeg = t.cue("C05").scalars.value("angle_deg", 142.3);
    // The lid points at the camera when the camera lies in the plane through
    // the hinge axis: seen along the axis, at this elevation.
    const V3 d = cam.position() - m_pivot;
    m_edgeOn = deg(std::atan2(d.y, d.x));
}

double Lid::angleAt(double tick) const { return m_t->valueAt("angle_curve", tick); }

void Lid::setOpenPlateBox(const QRectF &contentBoxPx)
{
    // Centre of the small attachment tab in P04's tight alpha bounds.
    // Align the painted contact, independent of the asymmetric face outline.
    const QPointF tab = contentBoxPx.topLeft() + QPointF(0.93 * contentBoxPx.width(), 0.91 * contentBoxPx.height());
    // At S01 f0112 the upright silhouette extends about 22% further
    // above the tab. Register the long and short axes of the artwork
    // once in plate space, before the projective rotation.
    const QPointF pivot = m_cam.project(m_pivot);
    const double tilt = std::atan2(contentBoxPx.height(), contentBoxPx.width());
    const M3 axes = M3::rotation({0, 0, 1}, tilt);
    m_openRegistration = M3::translation(tab.x(), tab.y()) * axes * M3::scaling(1.0 / 1.22, 1.0 / 0.83)
                         * axes.transposed() * M3::translation(-pivot.x(), -pivot.y());
}

LidPose Lid::pose(double tick) const
{
    LidPose p;
    p.angleDeg = angleAt(tick);
    const M3 C = m_cam.worldToCam();
    const V3 o = m_cam.position();
    const M3 cur = M3::rotation(m_axis, rad(p.angleDeg));
    const auto planeAt = [&](double heightClosed, const M3 &toRef, M3 *h, QList<double> *eq, M3 *nrot, double refDeg) {
        const V3 p0{m_centre.x, heightClosed, m_centre.z};
        const V3 pt = m_pivot + cur * (p0 - m_pivot);
        const V3 n = cur * V3{0, 1, 0};
        *h = planeHomography(m_cam, toRef, m_pivot, pt, n);
        const V3 nc = C * n;
        *eq = {nc.x, nc.y, nc.z, n.dot(pt - o)};
        *nrot = C * M3::rotation(m_axis, rad(p.angleDeg - refDeg)) * C.transposed();
    };
    planeAt(kTopHeightM, M3::rotation(m_axis, rad(-p.angleDeg)), &p.closedPlate, &p.planeClosed, &p.normalClosed, 0);
    planeAt(kHingeHeightM, M3::rotation(m_axis, rad(m_openDeg - p.angleDeg)), &p.openPlate, &p.planeOpen,
            &p.normalOpen, m_openDeg);
    p.openPlate = m_openRegistration * p.openPlate;

    // Track the outer edge throughout the P05 blend. Its lower end
    // stays registered to the same screen point as the P04 tab.
    const V3 mid{m_centre.x, 0.5 * (kTopHeightM + kHingeHeightM), m_centre.z};
    const V3 c = m_pivot + cur * (mid - m_pivot);
    // Seen edge-on, the disc is a segment from the hinge side to the far
    // side, along the lid's own radial direction (P05's bottom is the hinge side).
    const V3 radial = (cur * (mid - m_pivot)).normalized();
    const QPointF farEnd = m_cam.project(c + radial * m_radius), nearEnd = m_cam.project(m_pivot);
    const QPointF top(m_edgeRect.center().x(), m_edgeRect.top()), bottom(m_edgeRect.center().x(), m_edgeRect.bottom());
    // Similarity (scale + rotation + translation) taking the plate segment to the canvas segment.
    const QPointF dp = bottom - top, dc = nearEnd - farEnd;
    const double lp = std::hypot(dp.x(), dp.y()), lc = std::hypot(dc.x(), dc.y());
    const double s = lp > 0 ? lc / lp : 1, rot = std::atan2(dc.y(), dc.x()) - std::atan2(dp.y(), dp.x());
    M3 sim;
    sim.m = {s * std::cos(rot), -s * std::sin(rot), 0, s * std::sin(rot), s * std::cos(rot), 0, 0, 0, 1};
    const QPointF moved = sim.map(top);
    sim.m[2] = farEnd.x() - moved.x();
    sim.m[5] = farEnd.y() - moved.y();
    p.edgePlate = sim.inverted();

    const double d = p.angleDeg - m_edgeOn;
    const double main = smooth(0.2 * kEdgeBlendDeg, kEdgeBlendDeg, std::fabs(d));
    p.wEdge = 1 - main;
    p.wClosed = d < 0 ? main : 0;
    p.wOpen = d >= 0 ? main : 0;
    return p;
}

// ---- Hull --------------------------------------------------------------------

Hull::Hull(const Timeline &t, double lengthPx) : m_t(&t), m_len(lengthPx)
{
    const Anchors &a = t.anchors();
    m_pxPerM = a.pxPerM;
    m_axisX = a.ignitionOrigin.x() * a.widthPx;
    const QPointF c = anchorPoint(a, "A03_collar_rim", "center");
    const double rx = anchorNumber(a, "A03_collar_rim", "rx_px"), ry = anchorNumber(a, "A03_collar_rim", "ry_px");
    const double u = std::clamp((m_axisX - c.x()) / rx, -1.0, 1.0);
    m_rimY = c.y() + ry * std::sqrt(1 - u * u);
    const Cue &c06 = t.cue("C06"), &c08 = t.cue("C08");
    m_c06 = c06.tick;
    m_c08end = c08.tick + c08.durTicks;
    m_c09 = t.cue("C09").tick;
    m_v0 = c06.scalars.value("ejection_v_mps", 14.06);
    // The nose starts at the collar's front rim (hidden) with the measured
    // ejection velocity. The mortar gas keeps pushing just hard enough for
    // the tail to clear the rim when C08's occlusion ends.
    const double T = double(m_c08end - m_c06) / t.tickHz();
    m_a1 = std::max(0.0, 2.0 * (m_len / m_pxPerM - m_v0 * T) / (T * T));
    m_a2 = 15.0;   // first-stage thrust after C09, m/s^2 (starting value)
}

HullState Hull::at(double tick) const
{
    HullState s;
    s.axisXPx = m_axisX;
    s.rimFrontYPx = m_rimY;
    if (!m_t || tick < m_c06) return s;
    const double hz = m_t->tickHz();
    const double t = (tick - m_c06) / hz, t9 = (m_c09 - m_c06) / hz;
    double travel, v;
    if (t <= t9) {
        travel = m_v0 * t + 0.5 * m_a1 * t * t;
        v = m_v0 + m_a1 * t;
    } else {
        const double v9 = m_v0 + m_a1 * t9, dt = t - t9;
        travel = m_v0 * t9 + 0.5 * m_a1 * t9 * t9 + v9 * dt + 0.5 * m_a2 * dt * dt;
        v = v9 + m_a2 * dt;
    }
    s.noseYPx = m_rimY - travel * m_pxPerM;
    s.velocityPxS = v * m_pxPerM;
    s.visible = s.noseYPx + m_len > 0;
    s.occlusion = m_t->valueAt("occlusion", tick);
    return s;
}

int Hull::outOfViewTick() const
{
    for (int k = m_c06; k <= m_t->endTick(); ++k)
        if (!at(k).visible) return k;
    return -1;
}

// ---- Sabots ------------------------------------------------------------------

Sabots::Sabots(const Timeline &t, const Hull &hull) : m_t(&t)
{
    const Anchors &a = t.anchors();
    const Cue &c07 = t.cue("C07");
    const int n = int(c07.scalars.value("count", 5));
    const QList<double> stagger = c07.lists.value("stagger_ticks");
    const QPointF c = anchorPoint(a, "A06_sabot_spawn_ring", "center");
    const double rx = anchorNumber(a, "A06_sabot_spawn_ring", "rx_px"), ry = anchorNumber(a, "A06_sabot_spawn_ring", "ry_px");
    const double rot = rad(anchorNumber(a, "A06_sabot_spawn_ring", "rot_deg"));
    Rng rng(t.seed("sabots"));
    const double phase = rng.range(0, 2 * kPi);
    const double dt = 1.0 / t.tickHz();
    const int steps = c07.durTicks + 40;
    for (int i = 0; i < n; ++i) {
        Track tr;
        tr.spawnTick = c07.tick + int(i < stagger.size() ? stagger[i] : 5.0 * i);
        const double phi = phase + 2 * kPi * (i + rng.range(-0.18, 0.18)) / n;
        const double ex = rx * std::cos(phi), ey = ry * std::sin(phi);
        SabotState s;
        s.posPx = QPointF(c.x() + ex * std::cos(rot) - ey * std::sin(rot), c.y() + ex * std::sin(rot) + ey * std::cos(rot));
        // Initial velocity: the hull's own, plus a kick outward along the ring.
        const double up = hull.at(tr.spawnTick).velocityPxS * rng.range(0.55, 0.8);
        const double out = rng.range(5.0, 9.0) * a.pxPerM;
        s.velocityPxS = QPointF(out * std::cos(phi), -up + out * std::sin(phi) * ry / rx);
        s.spin = rng.range(3.0, 9.0) * (rng.next() < 0.5 ? -1 : 1);
        s.angle = rng.range(0, 2 * kPi);
        double tumble = rng.range(0, 2 * kPi);
        const double tumbleRate = rng.range(2.0, 5.0);
        const double spin0 = s.spin;
        const double g = kGravity * a.pxPerM, k = kDragPerM / a.pxPerM;
        for (int j = 0; j <= steps; ++j) {
            s.visible = true;
            s.facing = 0.35 + 0.65 * std::fabs(std::cos(tumble));
            tr.ticks << s;
            // Fixed 1/120 s step, semi-implicit Euler (CONTRACT 3.6).
            const double speed = std::hypot(s.velocityPxS.x(), s.velocityPxS.y());
            QPointF acc(-k * speed * s.velocityPxS.x(), g - k * speed * s.velocityPxS.y());
            s.velocityPxS += acc * dt;
            s.posPx += s.velocityPxS * dt;
            s.spin = spin0 * std::exp(-(j + 1) * dt / kSpinDecayS);
            s.angle += s.spin * dt;
            tumble += tumbleRate * std::exp(-(j + 1) * dt / kSpinDecayS) * dt;
        }
        m_tracks << tr;
    }
}

SabotState Sabots::at(int strip, double tick) const
{
    SabotState s;
    if (strip < 0 || strip >= m_tracks.size()) return s;
    const Track &tr = m_tracks[strip];
    const double local = tick - tr.spawnTick;
    if (local < 0 || local > tr.ticks.size() - 1) return s;
    const int i = std::min(int(local), int(tr.ticks.size()) - 2);
    const double f = local - i;
    const SabotState &a = tr.ticks[i], &b = tr.ticks[i + 1];
    s.visible = true;
    s.posPx = a.posPx + (b.posPx - a.posPx) * f;
    s.velocityPxS = a.velocityPxS + (b.velocityPxS - a.velocityPxS) * f;
    s.angle = a.angle + (b.angle - a.angle) * f;
    s.spin = a.spin + (b.spin - a.spin) * f;
    s.facing = a.facing + (b.facing - a.facing) * f;
    // The cue's opacity envelope, delayed by this strip's stagger.
    s.opacity = m_t->valueAt("sprite_opacity", m_t->cue("C07").tick + local);
    s.visible = s.opacity > 0;
    return s;
}

// ---- Plume -------------------------------------------------------------------

Plume::Plume(const Timeline &t, const Camera &cam, int cells) : m_t(&t), m_cam(cam), m_cells(cells)
{
    const Anchors &a = t.anchors();
    m_originPx = QPointF(a.ignitionOrigin.x() * a.widthPx, a.ignitionOrigin.y() * a.heightPx);
    const double depth = cam.onHeight(QPointF(a.siloCenter.x() * a.widthPx, a.siloCenter.y() * a.heightPx), 0).z;
    m_origin = cam.onDepth(m_originPx, depth);
    m_c09 = t.cue("C09").tick;
    const Cue &c14 = t.cue("C14");
    m_c14 = c14.tick;
    m_c14end = c14.tick + c14.durTicks;
    m_lights = std::clamp(int(t.cue("C11").scalars.value("plume_lights", 6)), 0, 8);
    // Eighteen slices in four groups, drawn in this order (far to near):
    // the stem over the collar, the mushrooming cap, the ground cloud rolling
    // out along the apron, and the billows that stand in front of the fire.
    Rng rng(t.seed("smoke"));
    static const int kinds[kPuffs] = {Stem, Stem, Stem, Stem, Cap, Cap, Cap, Cap, Cap, Ground, Ground, Ground, Ground, Ground, Ground,
                                      Front, Front, Front};
    int nth[4] = {0, 0, 0, 0};
    for (int i = 0; i < kPuffs; ++i) {
        Seed s;
        s.kind = kinds[i];
        const int k = nth[s.kind]++;
        // The last ground pair overlaps the stem. Otherwise the two
        // outward rolling banks leave an empty window down the middle.
        s.inner = s.kind == Ground && k >= 4;
        s.birth = m_c09 + 3.0 * k + rng.range(0, 4);
        // Alternate sides so that the cloud is balanced whatever the seed.
        s.side = (k % 2 ? 1.0 : -1.0) * rng.range(0.45, 1.0);
        s.rise = rng.range(0.8, 1.2);
        s.drift = rng.range(-1, 1);
        s.size = rng.range(0.85, 1.2);
        s.rot = rng.range(0, 2 * kPi);
        s.spin = rng.range(-0.12, 0.12);
        s.seed = rng.next();
        m_seeds << s;
        m_motion.emplace_back(s.seed, s.kind == Ground || s.kind == Front, (m_c14end - s.birth) / t.tickHz());
    }
}

double Plume::emitterKelvin(double tick) const { return scalarTrack(*m_t, "emitter_kelvin", tick); }

double Plume::emitterRadiusPx(double tick) const
{
    return scalarTrack(*m_t, "emitter_radius_m", tick) * m_t->anchors().pxPerM;
}

SphereLight Plume::emitter(double tick) const
{
    SphereLight l;
    l.posCam = m_cam.toCam(m_origin);
    l.radiusM = scalarTrack(*m_t, "emitter_radius_m", tick);
    l.intensity = m_t->valueAt("light", tick);
    l.kelvin = emitterKelvin(tick);
    return l;
}

QList<SphereLight> Plume::plumeLights(double tick) const
{
    QList<SphereLight> out;
    const double light = m_t->valueAt("light", tick);
    if (tick < m_c09 || light <= 0) return out;
    // The exhaust column behind the climbing hull: lights spaced up the
    // launch axis, cooler and dimmer with height.
    const double age = (tick - m_c09) / m_t->tickHz();
    const double top = std::min(70.0, 6.0 + 22.0 * age);     // metres above the collar
    for (int i = 0; i < m_lights; ++i) {
        const double f = (i + 1.0) / m_lights;
        SphereLight l;
        l.posCam = m_cam.toCam(m_origin + V3{0, top * f, 0});
        l.radiusM = 2.2 + 1.5 * f;
        l.intensity = light * 0.30 * (1.0 - 0.6 * f) * smooth(0, 0.6, age);
        l.kelvin = emitterKelvin(tick) - 500.0 * f;
        out << l;
    }
    return out;
}

QList<Puff> Plume::puffs(double tick) const
{
    QList<Puff> out;
    const double smoke = m_t->valueAt("smoke", tick);
    const double light = m_t->valueAt("light", tick);
    const double px = m_t->anchors().pxPerM;
    for (qsizetype index = 0; index < m_seeds.size(); ++index) {
        const Seed &s = m_seeds[index];
        Puff p;
        const double age = tick - s.birth;                   // ticks
        if (age < 0 || smoke <= 0 || tick >= m_c14end) { out << p; continue; }
        const double sec = age / m_t->tickHz();
        const double grow = std::sqrt(std::min(sec, 9.0) + 0.05);
        // Metres from the ignition origin: x to the right, y up. Sizes are the
        // slice's edge; the cloud inside fills about two thirds of it.
        double x = 0, y = 0, size = 1;
        switch (s.kind) {
        case Stem:      // over the collar, climbing slowly
            x = s.drift * (0.8 + 0.9 * grow);
            y = 2.6 + s.rise * (3.6 * (1 - std::exp(-sec / 1.0)) + 0.35 * sec);
            size = s.size * (6.8 + 2.4 * grow);
            break;
        case Cap:       // fast at first, slowing as it entrains air, and spreading
            x = s.side * (1.4 + 2.6 * grow);
            y = 4.6 + s.rise * (5.4 * (1 - std::exp(-sec / 0.8)) + 0.5 * sec);
            size = s.size * (8.4 + 3.6 * grow);
            break;
        case Ground:    // rolling out along the apron, to both sides
            x = s.side * (2.6 + 7.5 * (1 - std::exp(-sec / 1.7)));
            y = 0.9 + 0.5 * std::fabs(s.drift) + 0.9 * grow;
            size = s.size * (5.6 + 3.0 * grow);
            if (s.inner) {
                x *= 1.0 - 0.86 * smooth(0.55, 2.35, sec);
                y += (1.0 + s.drift) * smooth(0.3, 2.5, sec);
            }
            break;
        default:        // Front: between the camera and the fire, low
            x = s.side * (3.4 + 4.5 * (1 - std::exp(-sec / 1.5)));
            y = -1.6 + 0.4 * s.drift + 0.5 * grow;
            y += s.side * smooth(0.6, 2.1, sec);
            size = s.size * (7.4 + 3.4 * grow);
            break;
        }
        p.posPx = m_originPx + QPointF(x * px, -y * px);
        p.sizePx = size * px;                                // overdraw budget: see qa/phase07/REPORT.md
        p.rotation = s.rot + s.spin * sec;
        p.motion = m_motion[index].at(sec);
        p.frame = std::min(double(m_cells - 1), sec * (m_cells - 1) / 6.0);   // the study spans about 6 s
        // Soot is opaque almost at once; the cue's smoke envelope only fades it in.
        // From C14 the envelope is the dissipation itself: the slice thins with it
        // (smoke.frag breaks a thinning slice up into wisps).
        p.alpha = tick < m_c14 ? smooth(0, 10, age) * std::min(1.0, smoke * 6.0) : smoke;
        const double near = std::exp(-sec / 1.1);
        // At peak exposure the light shines through the foreground veil.
        if (s.kind == Front) p.alpha *= 1.0 - 0.80 * smooth(0.65, 1.0, light);
        p.heat = light * near;
        if (s.inner) p.heat += 0.45 * std::sqrt(light) * smooth(1.0, 2.2, sec);
        // Slices between the fire and the camera show their unlit side.
        p.lit = light * (0.45 + 0.55 * near) * (s.kind == Front ? 0.3 : 1.0);
        p.seed = s.seed;
        out << p;
    }
    return out;
}

// ---- Shockwave ----------------------------------------------------------------

Shock shockAt(const Timeline &t, double tick)
{
    Shock s;
    s.ampPx = t.valueAt("shock_px", tick);
    if (s.ampPx <= 0) return s;
    // The ring belongs to whichever of C06 and C09 fired last.
    const int c06 = t.cue("C06").tick, c09 = t.cue("C09").tick;
    const double local = (tick - (tick >= c09 ? c09 : c06)) / t.tickHz();
    s.radiusPx = 70.0 + 2600.0 * local;      // expansion rate: starting value, calibrated in Phase 7
    s.widthPx = 90.0 + 160.0 * local;
    return s;
}

// ---- Trigger -------------------------------------------------------------------

void TriggerMachine::hover(bool inside, double now)
{
    advance(now);
    if (inside == m_inside) return;
    m_inside = inside;
    m_leftAt = inside ? -1 : now;
    if (inside && m_state == Hidden) m_state = Shown;
}

TriggerMachine::Click TriggerMachine::click(double now)
{
    advance(now);
    switch (m_state) {
    case Shown:
        if (m_opacity < 0.5) return Ignored;       // not really there yet
        m_state = Armed;
        m_guardTarget = kGuardOpenDeg;
        return Clack;
    case Armed:
        if (m_guard < 0.5 * kGuardOpenDeg) return Ignored;   // the switch is still covered
        m_state = Launching;
        return Commit;
    case Hidden:
    case Launching:
        return Ignored;                            // clicks during a launch are ignored
    }
    return Ignored;
}

void TriggerMachine::sequenceEnded(double now)
{
    advance(now);
    if (m_state != Launching) return;
    m_state = m_inside ? Shown : Hidden;
    m_guard = m_guardTarget = m_guardVel = 0;
    m_opacity = 0;                                 // C01 faded it out; it comes back by hover
    m_leftAt = m_inside ? -1 : now;
}

bool TriggerMachine::advance(double now)
{
    if (!m_started) { m_started = true; m_last = now; }
    const double dt = std::max(0.0, now - m_last);
    m_last = now;

    if (m_state == Armed && !m_inside && m_leftAt >= 0 && now - m_leftAt >= kAutoCloseS) {
        m_state = Shown;                           // no stale armed state
        m_guardTarget = 0;
        m_autoClosed = true;
    }
    const double wantOpacity = m_state == Armed || m_state == Launching || (m_state == Shown && (m_inside || m_guard > 0))
                               ? 1 : 0;
    const double stepO = dt / kFadeS;
    const double before = m_opacity;
    m_opacity += std::clamp(wantOpacity - m_opacity, -stepO, stepO);
    if (std::fabs(wantOpacity - m_opacity) < 1e-9) m_opacity = wantOpacity;
    if (m_state == Shown && !m_inside && m_guard <= 0 && m_opacity <= 0) m_state = Hidden;

    const double stepG = dt * kGuardOpenDeg / kFlipS;
    const double g0 = m_guard;
    m_guard += std::clamp(m_guardTarget - m_guard, -stepG, stepG);
    if (std::fabs(m_guardTarget - m_guard) < 1e-9) m_guard = m_guardTarget;
    m_guardVel = dt > 0 ? (m_guard - g0) / dt : 0;

    return m_opacity != before || m_guard != g0 || m_guard != m_guardTarget || m_opacity != wantOpacity
           || (m_state == Armed && !m_inside);
}

// ---- Guard rig -------------------------------------------------------------------

M3 guardHomography(const Camera &cam, double angleDeg, bool open, const M3 &place, int canvasHeightPx)
{
    // The plate scene is given in a Z-up frame (x right, y forward, z up).
    // W swaps the last two axes.
    const auto toW = [](const V3 &b) { return V3{b.x, b.z, b.y}; };
    const M3 swap = M3::rows({1, 0, 0}, {0, 0, 1}, {0, 1, 0});
    const M3 console = M3::rotation({0, 0, 1}, rad(rig::kConsoleYawDeg)) * M3::rotation({1, 0, 0}, rad(rig::kConsoleTiltDeg));
    const V3 centre = cam.onDepth(QPointF(rig::kConsoleCanvasX * 2.0 * cam.principal().x(),
                                          rig::kConsoleCanvasY * 2.0 * cam.principal().y()), rig::kConsoleDepthM);
    const V3 pivot = centre + toW(console * V3{0, rig::kGuardPivotY, rig::kGuardPivotZ});
    const auto hood = [&](double a) { return console * M3::rotation({1, 0, 0}, rad(-a)); };   // Z-up frame
    const double ref = open ? TriggerMachine::kGuardOpenDeg : 0;
    const M3 cur = hood(angleDeg);
    // The guard plate is treated as a card hinged on the pin axis: the plane
    // passes through the axis, so the hinge edge stays on the pins at every angle.
    const V3 pt = pivot;
    const V3 n = toW(cur * V3{0, 0, 1});
    const M3 toRef = swap * (hood(ref) * cur.transposed()) * swap;
    M3 h = planeHomography(cam, toRef, pivot, pt, n);
    if (open) h = M3::translation(0, rig::kGuardOpenShiftY * canvasHeightPx) * h;
    return h * place.inverted();
}

} // namespace ptm
