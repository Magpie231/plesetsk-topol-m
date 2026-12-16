// Alignment marks for the Phase 8 mapping check (--align-marks dx,dy). The
// widget draws green crosses at fixed surface pixels; the overlay draws
// magenta crosses at the same pixels plus a known offset. In a screenshot the
// two sets must be apart by exactly that offset, everywhere on the output:
// any other distance is a mapping error between the two surfaces. Not scene
// content.
import QtQuick

Item {
    id: root
    property color colour: "#00ff00"
    property point offset: Qt.point(0, 0)
    readonly property var fx: [0.04, 0.27, 0.5, 0.73, 0.96]
    readonly property var fy: [0.05, 0.5, 0.95]
    Repeater {
        model: 15
        Item {
            required property int index
            // Whole surface pixels: a mark never straddles two.
            x: Math.round(root.fx[index % 5] * root.width) + root.offset.x
            y: Math.round(root.fy[Math.floor(index / 5)] * root.height) + root.offset.y
            Rectangle { x: -20; y: 0; width: 41; height: 1; color: root.colour }
            Rectangle { x: 0; y: -20; width: 1; height: 41; color: root.colour }
        }
    }
}
