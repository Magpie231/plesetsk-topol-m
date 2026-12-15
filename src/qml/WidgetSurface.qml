// Persistent widget surface: bottom layer, hero output, base scene only
// (CONTRACT 7.1). The scaffold has no scene content yet, so it is fully
// transparent unless the calibration pattern is requested.
import QtQuick

Item {
    id: root
    property int encoding: 0
    property int transformMode: 0
    property bool testPattern: false
    signal triggerClicked()

    Pipeline {
        anchors.fill: parent
        tick: seq.tick
        impulsePx: seq.impulse
        encoding: root.encoding
        transformMode: root.transformMode
        bitDepth: root.encoding === 1 ? 10 : 8
        bloomK: root.testPattern ? 0.15 : 0
        TestScene { anchors.fill: parent; visible: root.testPattern; emitterIntensity: 2.0 }
    }

    // The input region is the A05 rectangle only; this area covers it.
    MouseArea {
        x: seq.trigger.x * root.width; y: seq.trigger.y * root.height
        width: seq.trigger.width * root.width; height: seq.trigger.height * root.height
        acceptedButtons: Qt.LeftButton
        onClicked: root.triggerClicked()
    }
}
