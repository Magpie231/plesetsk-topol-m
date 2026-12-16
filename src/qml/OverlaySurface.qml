// Breakout overlay: overlay layer, hero output, click-through (CONTRACT 7.1).
// It is created and mapped once at startup and stays dormant (alpha 0, no
// redraws) except from C00 to C17, so going live costs nothing on the GUI
// thread (CONTRACT 5.1, v1.9). Elements that pass over windows are drawn here
// and nowhere else.
import QtQuick

Item {
    id: root
    property int encoding: 0
    property int transformMode: 0
    property bool testPattern: false
    property bool alignMarks: false
    property point alignOffset: Qt.point(0, 0)
    // Set from C++: true from C00 to C17.
    property bool live: false
    // While dormant nothing below may change, or the window would redraw.
    readonly property int liveTick: live ? seq.tick : 0

    Pipeline {
        anchors.fill: parent
        live: root.live
        tick: root.liveTick
        impulsePx: root.live ? seq.impulse : Qt.point(0, 0)
        encoding: root.encoding
        transformMode: root.transformMode
        bitDepth: root.encoding === 1 ? 10 : 8
        keepBloom: true
        bloomK: root.live ? seq.bloomK : 0
        veil: root.live ? seq.veil : 0
        Loader { anchors.fill: parent; active: scene.ready && !root.testPattern && !root.alignMarks; source: "FxScene.qml" }
        Loader { anchors.fill: parent; active: root.alignMarks; sourceComponent: AlignMarks { colour: "#ff00ff"; offset: root.alignOffset } }
        TestScene {
            anchors.fill: parent
            visible: root.testPattern
            emitterPos: seq.ignitionOrigin
            emitterIntensity: root.live ? 8.0 * seq.light : 0
            emitterRadiusPx: 0.03 * root.height
            kelvin: root.live ? seq.kelvin : 3400
        }
    }
}
