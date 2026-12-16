// Scene geometry and kinematics for Phases 5 to 7. Everything here is a pure
// function of the canonical anchors, the cues and a tick (CONTRACT 3.6): no
// clock, no device, no asset pixels. The shaders receive the results as
// uniforms.
//
// World space W: X right, Y up, Z forward (the camera's heading on the
// ground), origin on the apron under the camera, metres.
// Camera space C: x right, y down, z forward. A point projects to
//   px = principal + focal * (x / z, y / z)        in canvas pixels.
#pragma once
#include "cues.h"
#include <QList>
#include <QPointF>
#include <QRectF>
#include <array>

namespace ptm {

struct V3 {
    double x = 0, y = 0, z = 0;
    V3 operator+(const V3 &o) const { return {x + o.x, y + o.y, z + o.z}; }
    V3 operator-(const V3 &o) const { return {x - o.x, y - o.y, z - o.z}; }
    V3 operator*(double s) const { return {x * s, y * s, z * s}; }
    double dot(const V3 &o) const { return x * o.x + y * o.y + z * o.z; }
    V3 cross(const V3 &o) const { return {y * o.z - z * o.y, z * o.x - x * o.z, x * o.y - y * o.x}; }
    double length() const;
    V3 normalized() const;
};

struct M3 {
    std::array<double, 9> m{1, 0, 0, 0, 1, 0, 0, 0, 1};   // row-major
    static M3 rows(const V3 &a, const V3 &b, const V3 &c);
    static M3 rotation(const V3 &axis, double radians);   // Rodrigues
    static M3 outer(const V3 &a, const V3 &b);
    static M3 translation(double tx, double ty);          // 2D, homogeneous
    static M3 scaling(double sx, double sy);
    M3 operator*(const M3 &o) const;
    M3 operator+(const M3 &o) const;
    M3 operator*(double s) const;
    V3 operator*(const V3 &v) const;
    M3 transposed() const;
    M3 inverted() const;
    double det() const;
    QPointF map(const QPointF &p) const;                  // homography, with divide
    QList<double> toList() const;                         // row-major, scaled so that |m| max = 1
};

// The Phase 1 camera solve (CONTRACT 5.3).
class Camera {
public:
    Camera() = default;
    explicit Camera(const Anchors &a);
    double focalPx() const { return m_f; }
    double pitchUp() const { return m_pitch; }       // radians; the horizon is below the principal point
    V3 position() const { return {0, m_h, 0}; }
    QPointF principal() const { return m_pp; }
    M3 worldToCam() const { return m_c; }            // rotation only
    M3 k() const;                                    // pixels = K * camera point (then divide)
    V3 toCam(const V3 &world) const { return m_c * (world - position()); }
    QPointF project(const V3 &world) const;
    V3 ray(const QPointF &px) const;                 // unit direction in W
    V3 onHeight(const QPointF &px, double y) const;  // where the pixel's ray meets the plane Y = y
    V3 onDepth(const QPointF &px, double z) const;   // where it meets the plane Z = z
private:
    double m_f = 1, m_h = 0, m_pitch = 0;
    QPointF m_pp;
    M3 m_c;
};

// Homography that takes an output pixel showing a rigid plane at its current
// pose to the pixel of the same plane point at the reference pose (the pose a
// plate was rendered in). The plane is given at the current pose.
//   toRef:   X_ref = R * (X - pivot) + pivot,  in W
M3 planeHomography(const Camera &cam, const M3 &R, const V3 &pivot, const V3 &planePoint, const V3 &planeNormal);

// ---- Blast lid (CONTRACT 7.2, cues C03..C05, C16) -------------------------

struct LidPose {
    double angleDeg = 0;
    M3 closedPlate;       // output px -> P03 px (top face)
    M3 openPlate;         // output px -> P04 px (underside)
    M3 edgePlate;         // output px -> P05 px (fixed placement at the edge-on pose)
    double wClosed = 0, wOpen = 0, wEdge = 0;   // blend weights, sum <= 1
    QList<double> planeClosed, planeOpen;       // (n, d) in C for each plate's plane: n . x = d
    M3 normalClosed, normalOpen;                // plate normal (C, as stored) -> current C
};

class Lid {
public:
    Lid() = default;
    // lidCentrePx / lidRadiusPx: the closed lid's bounding ellipse in P03 (from the plate),
    // edgeRectPx: P05's bounding box. Heights in metres above the apron.
    Lid(const Timeline &t, const Camera &cam, QPointF lidCentrePx, double lidHalfWidthPx, QRectF edgeRectPx);
    double angleAt(double tick) const;            // degrees, from the cues' angle_curve
    LidPose pose(double tick) const;
    double edgeOnDeg() const { return m_edgeOn; } // the opening angle at which the lid points at the camera
    V3 pivot() const { return m_pivot; }
    double openStopDeg() const { return m_openDeg; }
    // P04 was rendered with the camera's sensor shifted so that the open lid
    // sits in the middle of its plate (render_raw_plates_blender.py,
    // centre_inventory). Given the plate's content box, this finds that shift
    // (plate px minus stage px) so that pose() can undo it.
    void setOpenPlateBox(const QRectF &contentBoxPx);
    QPointF openPlateShiftPx() const { return m_openShift; }
    QRectF openOutlinePx() const;                 // the open lid's outline on the stage, from the model
    static constexpr double kHingeHeightM = 0.19; // hinge axis above the apron (plate rig)
    static constexpr double kTopHeightM = 0.33;   // closed lid top face
    static constexpr double kEdgeBlendDeg = 20.0; // half-width of the P05 cross-blend
private:
    const Timeline *m_t = nullptr;
    Camera m_cam;
    V3 m_pivot, m_axis{0, 0, 1};
    V3 m_centre;            // lid centre on the closed top face
    double m_radius = 3.8;  // metres
    double m_edgeOn = 30, m_openDeg = 142.3;
    QRectF m_edgeRect;
    QPointF m_openShift;    // plate px = stage px + shift, for P04
};

// ---- Hull (cues C06..C12) --------------------------------------------------

struct HullState {
    bool visible = false;
    double noseYPx = 0;        // canvas y of the nose tip
    double axisXPx = 0;        // launch axis (A07 x)
    double velocityPxS = 0;    // upward speed
    double rimFrontYPx = 0;    // the collar's front rim at the axis: nothing shows below it while occluded
    double occlusion = 0;      // 1 = clip at the collar, 0 = free
};

class Hull {
public:
    Hull() = default;
    Hull(const Timeline &t, double lengthPx);
    HullState at(double tick) const;
    double mortarAccelMps2() const { return m_a1; }
    double boostAccelMps2() const { return m_a2; }
    int outOfViewTick() const;      // first tick with the tail above the canvas top
private:
    const Timeline *m_t = nullptr;
    double m_len = 0, m_pxPerM = 1, m_v0 = 0, m_a1 = 0, m_a2 = 0, m_rimY = 0, m_axisX = 0;
    int m_c06 = 0, m_c08end = 0, m_c09 = 0;
};

// ---- Sabot strips (cue C07, CONTRACT 3.5) ----------------------------------

struct SabotState {
    bool visible = false;
    QPointF posPx;             // strip centre, canvas px
    QPointF velocityPxS;
    double angle = 0;          // in-plane tumble, radians
    double spin = 0;           // rad/s
    double facing = 1;         // cos of the out-of-plane tumble: the strip's apparent thickness factor
    double opacity = 0;
};

class Sabots {
public:
    Sabots() = default;
    Sabots(const Timeline &t, const Hull &hull);
    int count() const { return int(m_tracks.size()); }
    SabotState at(int strip, double tick) const;
    static constexpr double kGravity = 9.81;       // m/s^2
    static constexpr double kDragPerM = 0.045;     // quadratic drag, tumbling flat plate
    static constexpr double kSpinDecayS = 1.6;
private:
    struct Track { int spawnTick = 0; QList<SabotState> ticks; };
    QList<Track> m_tracks;
    const Timeline *m_t = nullptr;
};

// ---- Emitter, plume lights and smoke puffs (cues C09..C14) ------------------

struct SphereLight {
    V3 posCam;                 // camera space
    double radiusM = 0;
    double intensity = 0;      // multiplies the thermal LUT colour at `u`
    double kelvin = 0;
};

struct Puff {
    QPointF posPx;             // centre, canvas px
    double sizePx = 0;         // billboard edge
    double rotation = 0;       // radians
    double frame = 0;          // flipbook frame, 0 .. cells-1 (fractional)
    double alpha = 0;
    double heat = 0;           // 0 .. 1, strength of the emissive term
    double lit = 0;            // 0 .. 1, how much of the fireball reaches it
    double seed = 0;           // 0 .. 1, decorrelates the curl lookup
};

class Plume {
public:
    Plume() = default;
    Plume(const Timeline &t, const Camera &cam, int cells = 24);
    static constexpr int kPuffs = 18;
    static constexpr int kFrontPuffs = 3;         // the last ones: drawn over the fireball
    QList<Puff> puffs(double tick) const;         // always kPuffs entries; alpha 0 = unused
    SphereLight emitter(double tick) const;       // the fireball
    QList<SphereLight> plumeLights(double tick) const;   // <= 8 along the plume axis
    double emitterKelvin(double tick) const;
    QPointF emitterPx() const { return m_originPx; }
    double emitterRadiusPx(double tick) const;
    V3 originWorld() const { return m_origin; }
private:
    const Timeline *m_t = nullptr;
    Camera m_cam;
    QPointF m_originPx;
    V3 m_origin;
    int m_cells = 24, m_c09 = 0, m_c14 = 0, m_c14end = 0, m_lights = 6;
    enum Kind { Stem, Cap, Ground, Front };
    struct Seed { double birth, side, rise, drift, size, rot, spin, ground, seed; int kind; };
    QList<Seed> m_seeds;
};

// ---- Shockwave ring and heat haze (CONTRACT 3.4) ----------------------------

struct Shock { double radiusPx = 0, widthPx = 1, ampPx = 0; };
Shock shockAt(const Timeline &t, double tick);

// ---- Trigger state machine (CONTRACT 7.2) -----------------------------------

class TriggerMachine {
public:
    enum State { Hidden, Shown, Armed, Launching };
    static constexpr double kFadeS = 0.200;       // hover fade-in
    static constexpr double kFlipS = 0.180;       // guard flip
    static constexpr double kAutoCloseS = 2.0;    // guard closes this long after the pointer leaves
    static constexpr double kGuardOpenDeg = 116;  // the P10 pose

    // Inputs carry the time in seconds on any monotonic clock.
    void hover(bool inside, double now);
    enum Click { Ignored, Clack, Commit };
    Click click(double now);                      // Clack = click 1, Commit = click 2 (fires C00)
    void sequenceEnded(double now);
    bool advance(double now);                     // returns true while something is animating

    State state() const { return m_state; }
    double opacity() const { return m_opacity; }          // housing + guard, before the C01 envelope
    double guardDeg() const { return m_guard; }           // 0 closed .. kGuardOpenDeg
    double guardDegPerS() const { return m_guardVel; }
    bool switchThrown() const { return m_state == Launching; }
    bool autoClosed() const { return m_autoClosed; }      // set when the last close was the timeout (plays the clack)
    void clearAutoClosed() { m_autoClosed = false; }
private:
    State m_state = Hidden;
    bool m_inside = false, m_autoClosed = false;
    double m_opacity = 0, m_guard = 0, m_guardVel = 0;
    double m_last = 0, m_leftAt = -1, m_guardTarget = 0;
    bool m_started = false;
};

// ---- Plate rig constants -----------------------------------------------------
// Where the toggle plates' own hinge sits. These describe how P08..P11 were
// rendered and are not in the Phase 4 manifest yet; they are checked against
// the plates by tools/check-scene.py.
namespace rig {
inline constexpr double kConsoleCanvasX = 0.5, kConsoleCanvasY = 0.52, kConsoleDepthM = 8.8;
inline constexpr double kConsoleTiltDeg = 67, kConsoleYawDeg = -9;
inline constexpr double kGuardPivotY = 1.9, kGuardPivotZ = 0.48;   // console-local metres
inline constexpr double kGuardTopZ = 1.897;                         // the hood's top plate above the pivot
inline constexpr double kGuardOpenShiftY = 0.34;                    // P10 is drawn this fraction of the canvas height lower
}

// Output px -> plate px for the guard at `angleDeg` (0 closed). `open` picks
// the P10 plate (rendered at kGuardOpenDeg, shifted) instead of P09.
// `place` maps plate px to canvas px (the trigger's scale and position).
M3 guardHomography(const Camera &cam, double angleDeg, bool open, const M3 &place, int canvasHeightPx);

} // namespace ptm
