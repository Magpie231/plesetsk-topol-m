// Persistent widget surface: bottom layer, hero output, base scene only
// (CONTRACT 7.1). Without processed assets it is fully transparent unless the
// calibration pattern is requested.
import QtQuick

Item {
    id: root
    property int encoding: 0
    property int transformMode: 0
    property bool testPattern: false
    property bool alignMarks: false
    property point alignOffset: Qt.point(0, 0)
    signal triggerClicked()

    Pipeline {
        anchors.fill: parent
        tick: seq.tick
        impulsePx: seq.impulse
        encoding: root.encoding
        transformMode: root.transformMode
        bitDepth: root.encoding === 1 ? 10 : 8
        bloomK: root.testPattern ? 0.15 : 0
        shock: scene.frame.shock; shockPx: scene.frame.shockPx
        haze: scene.frame.haze; hazePx: scene.frame.hazePx
        Loader { anchors.fill: parent; active: scene.ready && !root.testPattern; source: "BaseScene.qml" }
        TestScene { anchors.fill: parent; visible: root.testPattern; emitterIntensity: 2.0 }
        Loader { anchors.fill: parent; active: root.alignMarks; sourceComponent: AlignMarks { colour: "#00ff00" } }
    }

    // The input region is the A05 rectangle only; this area covers it.
    MouseArea {
        x: seq.trigger.x * root.width; y: seq.trigger.y * root.height
        width: seq.trigger.width * root.width; height: seq.trigger.height * root.height
        acceptedButtons: Qt.LeftButton
        hoverEnabled: true
        onContainsMouseChanged: scene.hover(containsMouse)
        onClicked: scene.ready ? scene.click() : root.triggerClicked()
    }
}
