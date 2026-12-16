// Unit tests for the scene geometry and kinematics (src/app/scene.*).
// Expected values are worked from docs/CONTRACT.md 5.3 and docs/TIMELINE_CUES.md.
// Plate measurements used as inputs (lid ellipse, P05 box, guard boxes) are
// those of the Phase 3 plates at 71eadfa.
#include "scene.h"
#include <cmath>
#include <cstdio>
#include <stdexcept>

static int failures = 0;
#define CHECK(cond) do { if (!(cond)) { std::printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #cond); ++failures; } } while (0)

static double dist(QPointF a, QPointF b) { return std::hypot(a.x() - b.x(), a.y() - b.y()); }

int main(int argc, char **argv)
{
    const QString repo = argc > 1 && argv[1][0] != '-' ? QString::fromLocal8Bit(argv[1]) : QStringLiteral(PTM_REPO_ROOT);
    const bool dump = argc > 1 && QByteArray(argv[argc - 1]) == "--dump";
    ptm::Timeline t;
    try {
        t = ptm::Timeline::load(repo + "/docs");
    } catch (const std::exception &e) {
        std::printf("FAIL load: %s\n", e.what());
        return 1;
    }
    using namespace ptm;
    const Camera cam(t.anchors());

    // The scalar fallback and packed integration produce the same motion.
    {
        gas::State packed, scalar;
        for (int i = 0; i < 600; ++i) {
            const gas::Channels force{std::sin(i * 0.1f), 0.17f, -0.9f, 0.3f};
            gas::step(packed, force);
            gas::scalarStep(scalar, force);
            for (int j = 0; j < 4; ++j) {
                CHECK(std::abs(packed.x[j] - scalar.x[j]) < 1e-5f);
                CHECK(std::abs(packed.v[j] - scalar.v[j]) < 1e-5f);
            }
        }
        const gas::Motion cloud(0.4f, false, 10), low(0.4f, true, 10);
        const auto middle = cloud.at(1.25);
        CHECK(cloud.at(-1) == gas::Channels{});
        CHECK(cloud.at(12) == cloud.at(10));
        CHECK(middle == cloud.at(1.25));
        CHECK(middle[1] > low.at(1.25)[1] && low.at(1.25)[1] > 0);
        for (int i = 0; i < 1200; ++i) {
            const auto a = cloud.at(i / 120.0);
            for (int j = 0; j < 4; ++j)
                CHECK(std::abs(a[j]) < (j == 2 ? 2.0 : 0.25));
        }
    }

    // ---- Camera ----
    CHECK(std::fabs(cam.focalPx() - 2170.89) < 0.05);
    // A point far away on the ground lies on the horizon line, y = 0.5625 * 2160.
    CHECK(std::fabs(cam.project({0, 0, 1e7}).y() - 1215.0) < 0.01);
    const QPointF silo(0.45 * 3840, 0.8167 * 2160);
    const V3 siloW = cam.onHeight(silo, 0);
    CHECK(std::fabs(siloW.y) < 1e-9 && siloW.z > 12.5 && siloW.z < 14.5);      // contract: about 13.3 m
    CHECK(dist(cam.project(siloW), silo) < 1e-6);
    CHECK(dist(cam.project(cam.onDepth(QPointF(700, 300), 9.0)), QPointF(700, 300)) < 1e-6);
    // Identity motion gives the identity homography.
    const M3 hid = planeHomography(cam, M3(), {0, 0, 0}, siloW, {0, 1, 0});
    CHECK(dist(hid.map(QPointF(1234, 567)), QPointF(1234, 567)) < 1e-6);

    // ---- Lid ----
    const Lid lid(t, cam, QPointF(1665.5, 1781), 674.5, QRectF(1865, 462, 105, 1317));
    {
        Lid registered = lid;
        registered.setOpenPlateBox(QRectF(1436, 624, 1261, 855));
        const QPointF tab(1436 + 1261 * 0.93, 624 + 855 * 0.91);
        const QPointF contact(3840 * (0.2797 + 0.3078) / 2, 2160 * (0.7778 + 0.8639) / 2);
        for (double k = 427; k <= 2542; k += 0.5) {
            const LidPose pose = registered.pose(k);
            if (pose.wOpen > 0)
                CHECK(dist(pose.openPlate.map(contact), tab) < 1e-5);
            if (pose.wEdge > 0)
                CHECK(dist(pose.edgePlate.map(contact), QPointF(1917.5, 1779)) < 1e-5);
        }
    }
    CHECK(std::fabs(lid.angleAt(0)) < 1e-9);
    CHECK(std::fabs(lid.angleAt(427 + 494) - 143.5) < 1e-6);          // overshoot peak
    CHECK(std::fabs(lid.angleAt(921 + 43) - 142.3) < 1e-6);           // locked stop
    CHECK(std::fabs(lid.angleAt(1300) - 142.3) < 1e-6);
    CHECK(std::fabs(lid.angleAt(2542)) < 1e-6);                       // closed again at C17
    CHECK(lid.edgeOnDeg() > 20 && lid.edgeOnDeg() < 45);
    {
        const LidPose closed = lid.pose(0), open = lid.pose(1300);
        for (QPointF p : {QPointF(1100, 1700), QPointF(1665, 1781), QPointF(2300, 1900)})
            CHECK(dist(closed.closedPlate.map(p), p) < 1e-6);         // closed: P03 is shown where it was rendered
        for (QPointF p : {QPointF(1500, 700), QPointF(2066, 1051), QPointF(2600, 1400)})
            CHECK(dist(open.openPlate.map(p), p) < 1e-6);             // at the stop: P04 likewise
        CHECK(closed.wClosed == 1 && closed.wOpen == 0 && closed.wEdge == 0);
        CHECK(open.wOpen == 1 && open.wClosed == 0 && open.wEdge == 0);
        // The hinge axis does not move: a point on it maps to itself at any angle.
        const QPointF onAxis = cam.project(lid.pivot());
        CHECK(dist(lid.pose(600).openPlate.map(onAxis), onAxis) < 1e-6);    // the underside plane holds the axis
        // The blend never jumps: weights change by a small amount per tick.
        double step = 0, sumMin = 1;
        for (int k = 1; k <= t.endTick(); ++k) {
            const LidPose a = lid.pose(k - 1), b = lid.pose(k);
            step = std::max({step, std::fabs(a.wClosed - b.wClosed), std::fabs(a.wOpen - b.wOpen), std::fabs(a.wEdge - b.wEdge)});
            sumMin = std::min(sumMin, b.wClosed + b.wOpen + b.wEdge);
        }
        CHECK(step < 0.2);
        CHECK(sumMin > 0.99);                                          // something is always fully there
        // The lid's far edge rises on screen as it opens.
        const V3 farEdge = cam.onHeight(QPointF(2330, 1781), Lid::kTopHeightM);
        const M3 h60 = lid.pose(427 + 96).closedPlate.inverted();     // 57.6 degrees
        CHECK(h60.map(cam.project(farEdge)).y() < cam.project(farEdge).y() - 200);
        if (dump) std::printf("lid: pivot (%.2f %.2f %.2f) m, edge-on at %.1f deg, stop %.1f deg\n", lid.pivot().x,
                              lid.pivot().y, lid.pivot().z, lid.edgeOnDeg(), lid.openStopDeg());
    }

    // ---- Hull ----
    const double hullLen = 3698;                                      // P06 at stage scale: 22.7 m
    const Hull hull(t, hullLen);
    CHECK(!hull.at(1021).visible);
    {
        const HullState s0 = hull.at(1022);
        CHECK(s0.visible && std::fabs(s0.noseYPx - s0.rimFrontYPx) < 1e-9);
        CHECK(std::fabs(s0.velocityPxS - 2290.4) < 0.5);              // the cue's ejection_v_px_s
        CHECK(std::fabs(s0.axisXPx - 0.4555 * 3840) < 1e-9);
        const HullState s8 = hull.at(1185);                           // C08 ends: the tail is at the rim
        CHECK(std::fabs(s8.noseYPx + hullLen - s8.rimFrontYPx) < 1e-6);
        CHECK(s8.occlusion < 1e-9 && hull.at(1100).occlusion == 1.0);
        CHECK(hull.mortarAccelMps2() > 0 && hull.mortarAccelMps2() < 10);
        CHECK(hull.outOfViewTick() > 1186 && hull.outOfViewTick() <= t.cue("C12").tick);
        for (int k = 1023; k < 1400; ++k) CHECK(hull.at(k).noseYPx < hull.at(k - 1).noseYPx);
        if (dump) std::printf("hull: mortar accel %.2f m/s^2, out of view at tick %d (C12 = %d)\n", hull.mortarAccelMps2(),
                              hull.outOfViewTick(), t.cue("C12").tick);
    }

    // ---- Sabots ----
    {
        const Sabots a(t, hull), b(t, hull);
        CHECK(a.count() == 5);
        const int c07 = t.cue("C07").tick;
        const int stagger[5] = {0, 5, 10, 14, 19};
        for (int i = 0; i < a.count(); ++i) {
            CHECK(!a.at(i, c07 + stagger[i] - 1).visible);
            const SabotState s = a.at(i, c07 + stagger[i] + 6);
            CHECK(s.visible && std::fabs(s.opacity - 1.0) < 1e-9);
            const SabotState spawn = a.at(i, c07 + stagger[i] + 0.001);
            CHECK(std::fabs(spawn.posPx.x() - 0.4555 * 3840) <= 206 && std::fabs(spawn.posPx.y() - 0.825 * 2160) <= 53);
            CHECK(spawn.velocityPxS.y() < 0);                          // leaves upward
            // Gravity: the vertical velocity grows by g * px_per_m per second, less drag.
            const SabotState late = a.at(i, c07 + stagger[i] + 120);
            CHECK(late.velocityPxS.y() > spawn.velocityPxS.y() + 600);
            CHECK(std::fabs(late.spin) < std::fabs(spawn.spin));       // spin decays
            for (double k : {0.0, 7.5, 33.0, 90.25, 140.0}) {          // same seed, same path
                const SabotState x = a.at(i, c07 + k), y = b.at(i, c07 + k);
                CHECK(x.posPx == y.posPx && x.angle == y.angle && x.opacity == y.opacity);
            }
            CHECK(!a.at(i, c07 + stagger[i] + 140).visible);          // the cue's opacity envelope has ended
            if (dump) std::printf("sabot %d: spawn (%.0f %.0f) v (%.0f %.0f) px/s spin %.1f rad/s; +0.5 s (%.0f %.0f)\n", i + 1,
                                  spawn.posPx.x(), spawn.posPx.y(), spawn.velocityPxS.x(), spawn.velocityPxS.y(),
                                  spawn.spin, a.at(i, c07 + stagger[i] + 60).posPx.x(), a.at(i, c07 + stagger[i] + 60).posPx.y());
        }
    }

    // ---- Plume, emitter, shock ----
    {
        const Plume p(t, cam), q(t, cam);
        CHECK(p.puffs(1000).size() == Plume::kPuffs);
        for (const Puff &f : p.puffs(1185)) CHECK(f.alpha == 0);
        double alphaMax = 0;
        for (const Puff &f : p.puffs(1560)) alphaMax = std::max(alphaMax, f.alpha);
        CHECK(alphaMax > 0.7 && alphaMax <= 1.0);
        for (const Puff &f : p.puffs(2243)) CHECK(f.alpha == 0);       // C14 has ended
        for (int k : {1200, 1301, 1500, 2000}) {
            const QList<Puff> a = p.puffs(k), b = q.puffs(k);
            for (int i = 0; i < a.size(); ++i)
                CHECK(a[i].posPx == b[i].posPx && a[i].alpha == b[i].alpha && a[i].frame == b[i].frame
                      && a[i].motion == b[i].motion);
            for (const Puff &f : a) CHECK(f.frame >= 0 && f.frame <= 23 && f.heat >= 0 && f.heat <= 1);
        }
        CHECK(std::fabs(p.emitterKelvin(1186) - 3400) < 1e-9 && std::fabs(p.emitterKelvin(1301) - 3600) < 1e-9);
        CHECK(std::fabs(p.emitterKelvin(1416) - 2600) < 1e-9 && p.emitterKelvin(1243) > 3400);
        CHECK(std::fabs(p.emitter(1301).radiusM - 4.5) < 1e-9 && std::fabs(p.emitter(1301).intensity - 1.0) < 1e-9);
        CHECK(p.emitter(1100).intensity == 0);
        CHECK(p.plumeLights(1100).isEmpty() && p.plumeLights(1400).size() == 6);
        CHECK(dist(cam.project(p.originWorld()), QPointF(0.4555 * 3840, 0.7833 * 2160)) < 1e-6);
        double amp = 0;
        for (int k = 0; k <= t.endTick(); ++k) {
            const Shock s = shockAt(t, k);
            amp = std::max(amp, s.ampPx);
            if (k < 1022 || (k >= 1070 && k < 1186) || k >= 1234) CHECK(s.ampPx == 0);   // life 0.4 s after C06 and C09
        }
        CHECK(std::fabs(amp - 6.0) < 1e-9);                            // never more than 6 px
    }

    // ---- Trigger state machine ----
    {
        TriggerMachine m;
        m.advance(0);
        CHECK(m.state() == TriggerMachine::Hidden && m.click(0.01) == TriggerMachine::Ignored);
        m.hover(true, 1.0);
        m.advance(1.1);
        CHECK(std::fabs(m.opacity() - 0.5) < 1e-9);                    // 200 ms fade, half way
        m.advance(1.2);
        CHECK(m.opacity() == 1.0 && m.state() == TriggerMachine::Shown);
        CHECK(m.click(1.3) == TriggerMachine::Clack && m.state() == TriggerMachine::Armed);
        CHECK(m.click(1.31) == TriggerMachine::Ignored);              // the guard still covers the switch
        m.advance(1.3 + 0.09);
        CHECK(std::fabs(m.guardDeg() - 58.0) < 1e-6 && m.guardDegPerS() > 600);
        m.advance(1.6);
        m.advance(1.7);
        CHECK(m.guardDeg() == TriggerMachine::kGuardOpenDeg && m.guardDegPerS() == 0);
        // Pointer leaves: the guard stays open for 2.0 s, then closes.
        m.hover(false, 2.0);
        m.advance(3.9);
        CHECK(m.state() == TriggerMachine::Armed && !m.autoClosed());
        m.advance(4.01);
        CHECK(m.state() == TriggerMachine::Shown && m.autoClosed());
        m.advance(4.5);
        CHECK(m.guardDeg() == 0);
        m.advance(5.0);
        CHECK(m.state() == TriggerMachine::Hidden && m.opacity() == 0);
        // Arm again and commit; clicks during the launch are ignored.
        m.hover(true, 6.0);
        m.advance(6.3);
        CHECK(m.click(6.3) == TriggerMachine::Clack);
        m.advance(6.6);
        CHECK(m.click(6.6) == TriggerMachine::Commit && m.state() == TriggerMachine::Launching && m.switchThrown());
        CHECK(m.click(7.0) == TriggerMachine::Ignored && m.click(20.0) == TriggerMachine::Ignored);
        m.hover(false, 21.0);
        m.sequenceEnded(27.8);
        CHECK(m.state() == TriggerMachine::Hidden && m.guardDeg() == 0 && m.opacity() == 0);
        // Coming back before the timeout keeps the guard open.
        m.hover(true, 30.0); m.advance(30.3); m.click(30.3); m.advance(30.6);
        m.hover(false, 31.0); m.hover(true, 32.5); m.advance(35.0);
        CHECK(m.state() == TriggerMachine::Armed && m.guardDeg() == TriggerMachine::kGuardOpenDeg);
    }

    // ---- Guard hinge ----
    {
        const M3 unit;
        // At its own pose each plate is shown unchanged (P10 with its recorded offset).
        CHECK(dist(guardHomography(cam, 0, false, unit, 2160).map(QPointF(1845, 850)), QPointF(1845, 850)) < 1e-6);
        const QPointF q = guardHomography(cam, TriggerMachine::kGuardOpenDeg, true, unit, 2160).map(QPointF(1880, 100));
        CHECK(dist(q, QPointF(1880, 100 + 0.34 * 2160)) < 1e-6);
        // Swinging the closed plate to the open angle puts the hood where the
        // open plate shows it: P10's box is x 1533..2231, y 422..1490 with the offset.
        const M3 swing = guardHomography(cam, TriggerMachine::kGuardOpenDeg, false, unit, 2160).inverted();
        const QPointF hoodCentre = swing.map(QPointF(1845, 900));
        CHECK(hoodCentre.x() > 1533 && hoodCentre.x() < 2231);
        CHECK(hoodCentre.y() + 0.34 * 2160 > 422 && hoodCentre.y() + 0.34 * 2160 < 1490);
        // The two plates agree about where a point is, at any angle in between.
        for (double a : {20.0, 58.0, 100.0}) {
            const M3 fromClosed = guardHomography(cam, a, false, unit, 2160).inverted();
            const M3 fromOpen = guardHomography(cam, a, true, unit, 2160).inverted();
            const QPointF viaOpen = fromOpen.map(guardHomography(cam, TriggerMachine::kGuardOpenDeg, true, unit, 2160)
                                                     .map(swing.map(QPointF(1845, 900))));
            CHECK(dist(fromClosed.map(QPointF(1845, 900)), viaOpen) < 1e-3);
        }
        if (dump) std::printf("guard: hood centre at 116 deg -> (%.0f %.0f) on the canvas, (%.0f %.0f) in P10\n", hoodCentre.x(),
                              hoodCentre.y(), hoodCentre.x(), hoodCentre.y() + 0.34 * 2160);
    }

    if (failures) { std::printf("%d scene check(s) FAILED\n", failures); return 1; }
    std::printf("OK scene: camera, lid, hull, 5 sabots, %d puffs, shock, trigger, guard hinge\n", Plume::kPuffs);
    return 0;
}
