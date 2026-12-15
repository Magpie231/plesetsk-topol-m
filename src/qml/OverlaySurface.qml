// Transient breakout overlay: overlay layer, hero output, click-through,
// mapped from C00 to C17 (CONTRACT 7.1). Elements that pass over windows are
// drawn here and nowhere else. The scaffold drives the pipeline from the cue
// envelopes; it draws the calibration emitter only with --test-pattern.
import QtQuick

Item {
    id: root
    property int encoding: 0
    property int transformMode: 0
    property bool testPattern: false

    Pipeline {
        anchors.fill: parent
        tick: seq.tick
        impulsePx: seq.impulse
        encoding: root.encoding
        transformMode: root.transformMode
        bitDepth: root.encoding === 1 ? 10 : 8
        bloomK: seq.bloomK
        veil: seq.veil
        TestScene {
            anchors.fill: parent
            visible: root.testPattern
            emitterPos: seq.ignitionOrigin
            emitterIntensity: 8.0 * seq.light
            emitterRadiusPx: 0.03 * root.height
            kelvin: seq.kelvin
        }
    }
}
