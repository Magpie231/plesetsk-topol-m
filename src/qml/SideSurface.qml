// Side-monitor flash: overlay layer, click-through, mapped from C09 to C12.
// The gradient starts at the edge that faces the hero output; the edge is
// worked out from output geometry at run time (CONTRACT 7.4).
import QtQuick

Item {
    id: root
    property int encoding: 0
    property point innerEdge: Qt.point(1, 0)

    Pipeline {
        anchors.fill: parent
        tick: seq.tick
        encoding: root.encoding
        transformMode: 0          // side outputs are SDR
        bitDepth: 8
        ShaderEffect {
            anchors.fill: parent
            property point innerEdge: root.innerEdge
            property real intensity: seq.light
            property real kelvin: seq.kelvin
            property real reach: 0.35
            fragmentShader: "qrc:/shaders/side_flash.frag.qsb"
        }
    }
}
