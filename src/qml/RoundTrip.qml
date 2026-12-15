// Premultiplied round-trip test: a 16-bit premultiplied image goes through
// the texture loader and one pass into a float target, texel for texel.
import QtQuick
import Ptm.Native

Item {
    id: root
    property string testImage
    RawTexture { id: img; source: root.testImage; nearest: true }
    ShaderEffect {
        width: img.implicitWidth; height: img.implicitHeight
        property var source: img
        fragmentShader: "qrc:/shaders/passthrough.frag.qsb"
    }
}
