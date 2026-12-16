// One isolated plate, drawn through a homography (shaders/sprite.frag).
// It is never hidden with `visible` or `opacity`: a plate that is not shown
// has weight 0, so its pipeline and textures exist from the first frame and
// showing it later costs nothing (CONTRACT 5.1).
import QtQuick

ShaderEffect {
    id: fx
    property var s                        // per-tick state: rect, h, h0, weight, taps, plane, nrot, clip
    property var st                       // scene.stage
    property var lf                       // scene.frame, for the lights; null = unlit
    property string plate
    property real k: 1                    // canvas px -> item px
    property real fade: 1
    property var albedo
    property var nra
    property var hmm
    property real ambient: s.ambient === undefined ? 1 : s.ambient
    property real emissive: 0
    property real solid: 0                // 1: a solid slab, see sprite.frag

    readonly property vector4d r: s.rect
    x: r.x * k; y: r.y * k; width: r.z * k; height: r.w * k

    property vector4d itemRect: r
    property matrix4x4 hNow: s.h
    property matrix4x4 hOpen: s.h0
    property vector4d texRect: st.rects[plate]
    property real taps: s.taps === undefined ? 1 : s.taps
    property real weight: s.weight * fade
    property vector4d plane: s.plane === undefined ? Qt.vector4d(0, 0, 1, 10) : s.plane
    property matrix4x4 nrot: s.nrot === undefined ? Qt.matrix4x4() : s.nrot
    property vector4d cam: st.cam
    property point pitch: st.pitch
    property real relight: lf ? lf.relight : 0
    property vector4d emitter: lf ? lf.emitter : Qt.vector4d(0, 0, 1, 0.01)
    property vector4d emitterCol: lf ? lf.emitterCol : Qt.vector4d(0, 0, 0, 0)
    property vector4d apronTint: st.apronTint
    property vector4d clipEllipse: st.collar
    property real clipOn: s.clip === undefined ? 0 : s.clip
    fragmentShader: "qrc:/shaders/sprite.frag.qsb"
}
