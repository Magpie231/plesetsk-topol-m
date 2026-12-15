// Three-layer bloom on a 7-level pyramid (CONTRACT 3.3). The down chain is
// the 13-tap filter, the up chain a tent filter that adds each level's layer
// weight on the way. Levels 1, 5 and 7 carry the core, scatter and veil
// layers: at 2160 px height their footprints are about 0.2 %, 3 % and 15 % of
// the frame height. All targets are linear RGBA16F.
import QtQuick

Item {
    id: root
    property var source                // scene texture provider, premultiplied linear
    property real veil: 0              // 0 .. 1, peak-ignition envelope
    property bool active: true
    property real coreWeight: 0.45
    property real scatterWeight: 0.40
    property real veilWeight: 0.15
    readonly property real norm: coreWeight + scatterWeight + veilWeight * veil
    readonly property var result: u1   // finest accumulated level (half resolution)
    readonly property size resultTexel: Qt.size(1 / lw(1), 1 / lh(1))

    function lw(i) { return Math.max(1, Math.ceil(width / Math.pow(2, i))) }
    function lh(i) { return Math.max(1, Math.ceil(height / Math.pow(2, i))) }

    component Down: ShaderEffect {
        property var source
        property int level: 1
        property size srcTexel: Qt.size(1 / root.lw(level - 1), 1 / root.lh(level - 1))
        width: root.lw(level); height: root.lh(level)
        visible: false
        layer.enabled: root.active
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: true
        fragmentShader: "qrc:/shaders/bloom_down.frag.qsb"
    }
    component Up: ShaderEffect {
        property var coarse
        property var level
        property int n: 1
        property real weight: 0
        property real coarseScale: 1
        property size coarseTexel: Qt.size(1 / root.lw(n + 1), 1 / root.lh(n + 1))
        width: root.lw(n); height: root.lh(n)
        visible: false
        layer.enabled: root.active
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: true
        fragmentShader: "qrc:/shaders/bloom_up.frag.qsb"
    }

    Down { id: d1; level: 1; source: root.source }
    Down { id: d2; level: 2; source: d1 }
    Down { id: d3; level: 3; source: d2 }
    Down { id: d4; level: 4; source: d3 }
    Down { id: d5; level: 5; source: d4 }
    Down { id: d6; level: 6; source: d5 }
    Down { id: d7; level: 7; source: d6 }

    Up { id: u6; n: 6; coarse: d7; level: d6; coarseScale: root.veilWeight * root.veil / root.norm }
    Up { id: u5; n: 5; coarse: u6; level: d5; weight: root.scatterWeight / root.norm }
    Up { id: u4; n: 4; coarse: u5; level: d4 }
    Up { id: u3; n: 3; coarse: u4; level: d3 }
    Up { id: u2; n: 2; coarse: u3; level: d2 }
    Up { id: u1; n: 1; coarse: u2; level: d1; weight: root.coreWeight / root.norm }
}
