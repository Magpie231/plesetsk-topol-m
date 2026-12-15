// Calibration pattern (see shaders/test_scene.frag). Shown only with
// --test-pattern; it is not scene content.
import QtQuick

ShaderEffect {
    property size resolution: Qt.size(width, height)
    property point emitterPos: Qt.point(0.5, 0.6)
    property real emitterIntensity: 8.0
    property real emitterRadiusPx: 60
    property real kelvin: 3400
    fragmentShader: "qrc:/shaders/test_scene.frag.qsb"
}
