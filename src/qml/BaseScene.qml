// Base scene, drawn on the widget surface only (CONTRACT 7.1): sky, pad, the
// silo lid on its projective hinge, the launch toggle, and all relighting of
// the pad. Nothing here is drawn by the overlay.
import QtQuick
import Ptm.Native

Item {
    id: root
    readonly property var st: scene.stage
    readonly property var f: scene.frame
    readonly property var tr: scene.trigger
    readonly property real k: width / st.canvas.width
    property bool showLid: true
    property bool showPad: true

    RawTexture { id: skyT; source: "asset:sky.albedo" }
    RawTexture { id: padA; source: "asset:pad.albedo" }
    RawTexture { id: padN; source: "asset:pad.nra" }
    RawTexture { id: padH; source: "asset:pad.hmm"; nearest: true }      // heights and material ids: never interpolated
    RawTexture { id: curlT; source: "asset:curl"; repeat: true }

    // Fireball visibility, quarter resolution.
    ShaderEffect {
        id: shadowPass
        width: Math.ceil(root.width / 4); height: Math.ceil(root.height / 4)
        visible: false
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: true
        property size canvas: root.st.canvas
        property vector4d cam: root.st.cam
        property point pitch: root.st.pitch
        property vector4d emitter: root.f.emitter
        property real relight: root.f.relight
        property var hmm: padH
        fragmentShader: "qrc:/shaders/shadow.frag.qsb"
    }
    // Lit apron radiance, then two reductions: the secondary emitter of the
    // one indirect bounce.
    ShaderEffect {
        id: apronPass
        width: Math.ceil(root.width / 8); height: Math.ceil(root.height / 8)
        visible: false
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: true
        property size canvas: root.st.canvas
        property vector4d cam: root.st.cam
        property point pitch: root.st.pitch
        property vector4d emitter: root.f.emitter
        property vector4d emitterCol: root.f.emitterCol
        property real relight: root.f.relight * root.f.bounce
        property var albedo: padA
        property var nra: padN
        property var hmm: padH
        property var shadow: shadowPass
        fragmentShader: "qrc:/shaders/apron.frag.qsb"
    }
    component Reduce: ShaderEffect {
        property var source
        property size srcTexel: Qt.size(1 / source.width, 1 / source.height)
        width: Math.ceil(source.width / 2); height: Math.ceil(source.height / 2)
        visible: false
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: true
        fragmentShader: "qrc:/shaders/bloom_down.frag.qsb"
    }
    Reduce { id: apron16; source: apronPass }
    Reduce { id: apron32; source: apron16 }

    ShaderEffect {
        anchors.fill: parent
        property size canvas: root.st.canvas
        property vector4d cam: root.st.cam
        property point pitch: root.st.pitch
        property real idleTime: scene.idleTime
        property real microLife: scene.microLife ? 1 : 0
        property real relight: root.showPad ? root.f.relight : 0
        property vector4d emitter: root.f.emitter
        property vector4d emitterCol: root.f.emitterCol
        property vector4d l1: root.f.lightPos[0]; property vector4d c1: root.f.lightCol[0]
        property vector4d l2: root.f.lightPos[1]; property vector4d c2: root.f.lightCol[1]
        property vector4d l3: root.f.lightPos[2]; property vector4d c3: root.f.lightCol[2]
        property vector4d l4: root.f.lightPos[3]; property vector4d c4: root.f.lightCol[3]
        property vector4d l5: root.f.lightPos[4]; property vector4d c5: root.f.lightCol[4]
        property vector4d l6: root.f.lightPos[5]; property vector4d c6: root.f.lightCol[5]
        property vector4d l7: root.f.lightPos[6]; property vector4d c7: root.f.lightCol[6]
        property vector4d l8: root.f.lightPos[7]; property vector4d c8: root.f.lightCol[7]
        property vector4d fogCol: root.f.fogCol
        property vector4d vignette: root.st.vignette
        property real debugView: scene.debugView
        property var sky: skyT
        property var albedo: padA
        property var nra: padN
        property var hmm: padH
        property var shadow: shadowPass
        property var bounce: apron32
        property var curl: curlT
        property real treeZ: root.st.treeZ
        visible: root.showPad          // offline checks only; always shown on a surface
        fragmentShader: "qrc:/shaders/pad.frag.qsb"
    }

    // ---- Lid: three plates, cross-blended through the edge-on pose ----
    RawTexture { id: lcA; source: "asset:lid_closed.albedo" } RawTexture { id: lcN; source: "asset:lid_closed.nra" }
    RawTexture { id: lcH; source: "asset:lid_closed.hmm"; nearest: true }
    RawTexture { id: loA; source: "asset:lid_open.albedo" } RawTexture { id: loN; source: "asset:lid_open.nra" }
    RawTexture { id: loH; source: "asset:lid_open.hmm"; nearest: true }
    RawTexture { id: leA; source: "asset:lid_edge.albedo" } RawTexture { id: leN; source: "asset:lid_edge.nra" }
    RawTexture { id: leH; source: "asset:lid_edge.hmm"; nearest: true }
    readonly property real lidFade: showLid ? 1 : 0
    PlateSprite { plate: "lid_closed"; solid: 1; s: root.f.lidClosed; st: root.st; lf: root.f; k: root.k; fade: root.lidFade; albedo: lcA; nra: lcN; hmm: lcH }
    PlateSprite { plate: "lid_edge"; s: root.f.lidEdge; st: root.st; lf: root.f; k: root.k; fade: root.lidFade; albedo: leA; nra: leN; hmm: leH }
    PlateSprite { plate: "lid_open"; solid: 1; s: root.f.lidOpen; st: root.st; lf: root.f; k: root.k; fade: root.lidFade; albedo: loA; nra: loN; hmm: loH }

    // ---- Launch toggle (A05) ----
    RawTexture { id: thA; source: "asset:housing.albedo" } RawTexture { id: thN; source: "asset:housing.nra" }
    RawTexture { id: thH; source: "asset:housing.hmm"; nearest: true }
    RawTexture { id: tcA; source: "asset:housing_clear.albedo" } RawTexture { id: tcN; source: "asset:housing_clear.nra" }
    RawTexture { id: tcH; source: "asset:housing_clear.hmm"; nearest: true }
    RawTexture { id: tsA; source: "asset:switch.albedo" } RawTexture { id: tsN; source: "asset:switch.nra" }
    RawTexture { id: tsH; source: "asset:switch.hmm"; nearest: true }
    RawTexture { id: gcA; source: "asset:guard_closed.albedo" } RawTexture { id: gcN; source: "asset:guard_closed.nra" }
    RawTexture { id: gcH; source: "asset:guard_closed.hmm"; nearest: true }
    RawTexture { id: goA; source: "asset:guard_open.albedo" } RawTexture { id: goN; source: "asset:guard_open.nra" }
    RawTexture { id: goH; source: "asset:guard_open.hmm"; nearest: true }
    readonly property real trFade: showPad ? tr.opacity : 0
    PlateSprite { plate: "housing"; s: root.tr.housing; st: root.st; k: root.k; fade: root.trFade; albedo: thA; nra: thN; hmm: thH
             emissive: 6.0 * root.tr.legend }      // the backlit legend lights as the guard lifts
    PlateSprite { plate: "housing"; s: root.tr.housingClear; st: root.st; k: root.k; fade: root.trFade; albedo: tcA; nra: tcN; hmm: tcH
                  emissive: 6.0 * root.tr.legend }
    PlateSprite { plate: "switch"; s: root.tr.lever; st: root.st; k: root.k; fade: root.trFade; albedo: tsA; nra: tsN; hmm: tsH }
    PlateSprite { plate: "guard_closed"; s: root.tr.guardClosed; st: root.st; k: root.k; fade: root.trFade; albedo: gcA; nra: gcN; hmm: gcH }
    PlateSprite { plate: "guard_open"; s: root.tr.guardOpen; st: root.st; k: root.k; fade: root.trFade; albedo: goA; nra: goN; hmm: goH }
}
