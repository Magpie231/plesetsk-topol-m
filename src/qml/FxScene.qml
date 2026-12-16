// Breakout elements, drawn on the overlay surface only (CONTRACT 7.1): the
// hull, the sabot strips, the fireball, the smoke and the light spill. Bloom
// is applied by the overlay's pipeline. Nothing here is drawn by the widget.
// No item is ever hidden: an unused one has zero weight or alpha.
import QtQuick
import Ptm.Native

Item {
    id: root
    readonly property var st: scene.stage
    readonly property var f: scene.frame
    readonly property real k: width / st.canvas.width
    property bool showHull: true
    property bool showFire: true

    RawTexture { id: lutT; source: "asset:lut" }
    RawTexture { id: curlT; source: "asset:curl"; repeat: true }
    RawTexture { id: rltT; source: "asset:smoke.rlt" }
    RawTexture { id: bbfT; source: "asset:smoke.bbf" }
    RawTexture { id: huA; source: "asset:hull.albedo" } RawTexture { id: huN; source: "asset:hull.nra" }
    RawTexture { id: huH; source: "asset:hull.hmm"; nearest: true }

    PlateSprite { plate: "hull"; s: root.f.hull; st: root.st; lf: root.f; k: root.k; fade: root.showHull ? 1 : 0
             albedo: huA; nra: huN; hmm: huH }

    Repeater {
        model: root.st.sabotCount
        Item {
            id: strip
            required property int index
            readonly property string name: "sabot" + (index + 1)
            RawTexture { id: sA; source: "asset:" + strip.name + ".albedo" }
            RawTexture { id: sN; source: "asset:" + strip.name + ".nra" }
            RawTexture { id: sH; source: "asset:" + strip.name + ".hmm"; nearest: true }
            PlateSprite { plate: strip.name; s: root.f.sabots[strip.index]; st: root.st; lf: root.f; k: root.k
                     fade: root.showHull ? 1 : 0; albedo: sA; nra: sN; hmm: sH }
        }
    }

    // Light spill over whatever is below the overlay: additive only.
    ShaderEffect {
        anchors.fill: parent
        property size canvas: root.st.canvas
        property point centre: root.f.emitterPx
        property real radiusPx: 5.0 * root.f.emitterRadiusPx
        property real intensity: root.showFire ? root.f.light : 0
        property real uEmitter: root.f.emitterU
        property real lutPeak: root.st.lutPeak
        property real gain: root.st.spillGain
        property var lut: lutT
        fragmentShader: "qrc:/shaders/spill.frag.qsb"
    }

    component SmokeSlice: ShaderEffect {
        property int slot: 0
        readonly property var p: root.f.puffs[slot]
        x: p.rect.x * root.k; y: p.rect.y * root.k; width: p.rect.z * root.k; height: p.rect.w * root.k
        property size grid: root.st.grid
        property real frame: p.frame
        property vector4d gasMotion: p.gasMotion
        property real cells: root.st.cells
        property real turn: p.rotation
        property real alpha: root.showFire ? p.alpha : 0
        property real heat: p.heat
        property real lit: p.lit
        property real seed: p.seed
        property real time: root.f.time
        property vector4d lightDir: p.lightDir
        property vector4d lightCol: root.f.emitterCol
        property vector4d skyTop: root.st.skyTop
        property vector4d skyHorizon: root.st.skyHorizon
        property vector4d smokeAlbedo: root.st.smokeAlbedo
        property real fireScatter: root.st.fireScatter
        property real emissiveGain: root.st.emissiveGain
        property real lutPeak: root.st.lutPeak
        property real crease: root.st.smokeCrease
        property real relief: root.st.smokeRelief
        property var rlt: rltT
        property var bbf: bbfT
        property var lut: lutT
        property var curl: curlT
        fragmentShader: "qrc:/shaders/smoke.frag.qsb"
    }

    // The cloud behind and beside the fire, the fireball, then the billows
    // that stand between the fire and the camera.
    Repeater {
        model: root.st.puffCount - root.st.puffFront
        SmokeSlice { required property int index; slot: index }
    }

    ShaderEffect {
        readonly property real half: 3.0 * root.f.emitterRadiusPx * root.st.fireSize * root.k
        x: root.f.emitterPx.x * root.k - half; y: root.f.emitterPx.y * root.k - half
        width: 2 * half; height: 2 * half
        property real intensity: root.showFire ? root.f.light : 0
        property real radiusFrac: 1 / 3
        property real uCore: 0.05
        property real uEdge: root.f.fireRimU
        property real lutPeak: root.st.lutPeak
        property real time: root.f.time
        property real gain: root.st.fireGain
        property real fold: root.st.fireFold
        property real lobes: root.st.fireLobes
        property real uBody: root.st.fireBodyU
        property var lut: lutT
        property var curl: curlT
        fragmentShader: "qrc:/shaders/fireball.frag.qsb"
    }

    Repeater {
        model: root.st.puffFront
        SmokeSlice { required property int index; slot: root.st.puffCount - root.st.puffFront + index }
    }
}
