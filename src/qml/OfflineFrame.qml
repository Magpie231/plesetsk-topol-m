// Root of the offline frame(t) render (CONTRACT 3.6). Both surfaces' content
// is composed into one native-resolution frame.
import QtQuick

Item {
    id: root
    property bool testPattern: false
    property int encoding: 0
    property real bloomOverride: -1
    property bool base: true           // the widget's draw list
    property bool fx: true             // the overlay's draw list
    property string only: ""           // "lid": nothing but the lid plates (blend check)

    Pipeline {
        anchors.fill: parent
        tick: seq.tick
        impulsePx: seq.impulse
        encoding: root.encoding
        transformMode: 0
        bitDepth: 8
        bloomK: root.bloomOverride >= 0 ? root.bloomOverride : seq.bloomK
        veil: root.bloomOverride >= 0 ? 1 : seq.veil
        shock: scene.frame.shock; shockPx: scene.frame.shockPx
        haze: scene.frame.haze; hazePx: scene.frame.hazePx
        Loader {
            anchors.fill: parent; active: scene.ready && !root.testPattern && root.base; source: "BaseScene.qml"
            onLoaded: item.showPad = Qt.binding(() => root.only === "")
        }
        Loader { anchors.fill: parent; active: scene.ready && !root.testPattern && root.fx && root.only === ""; source: "FxScene.qml" }
        TestScene {
            anchors.fill: parent
            visible: root.testPattern
            emitterPos: seq.ignitionOrigin
            emitterIntensity: 8.0 * (root.bloomOverride >= 0 ? 1 : seq.light)
            emitterRadiusPx: 0.03 * root.height
            kelvin: seq.kelvin
        }
    }
}
