// Side-monitor flash: overlay layer, click-through. Created and mapped once
// at startup; dormant (alpha 0, no redraws) except from C09 to C12.
// The gradient starts at the edge that faces the hero output; the edge is
// worked out from output geometry at run time (CONTRACT 7.4).
import QtQuick

Item {
    id: root
    property int encoding: 0
    property point innerEdge: Qt.point(1, 0)
    property bool live: false

    Pipeline {
        anchors.fill: parent
        live: root.live
        tick: root.live ? seq.tick : 0
        encoding: root.encoding
        transformMode: 0          // side outputs are SDR
        bitDepth: 8
        ShaderEffect {
            anchors.fill: parent
            property point innerEdge: root.innerEdge
            property real intensity: root.live ? seq.sideLight : 0
            property real kelvin: root.live ? seq.kelvin : 3400
            property real reach: 0.35
            property vector4d lutColour: root.live ? scene.frame.emitterTint : Qt.vector4d(0, 0, 0, 0)
            fragmentShader: "qrc:/shaders/side_flash.frag.qsb"
        }
    }
}
