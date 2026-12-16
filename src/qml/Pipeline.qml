// Shared render chain for every surface: scene (linear RGBA16F, premultiplied)
// -> bloom -> AgX -> output encoding -> blue-noise dither.
import QtQuick
import Ptm.Native

Item {
    id: root
    default property alias sceneContent: content.data
    // Micro-impulse (CONTRACT 8): a sub-pixel offset applied in the output
    // shader, never to the window. Pixels at 3840x2160.
    property point impulsePx: Qt.point(0, 0)
    // Shockwave and heat haze (CONTRACT 3.4): they bend this surface's own
    // buffer only. Canvas pixels.
    property vector4d shock: Qt.vector4d(0, 0, 0, 1)
    property real shockPx: 0
    property vector4d haze: Qt.vector4d(0, 0, 1, 0)
    property real hazePx: 0
    property real bloomK: 0
    property real veil: 0
    property int tick: 0
    property int transformMode: 0     // 0 SDR, 1 HDR
    property int encoding: 0          // 0 sRGB, 1 scRGB, 2 scene-linear passthrough
    property real headroom: 4.0
    property real whiteScale: 1.0
    property int bitDepth: 8
    // false = dormant: the surface shows nothing (alpha 0). The whole chain
    // stays built, so going live needs no new pipeline or render target.
    property bool live: true
    // Keep the bloom targets allocated while the mix is 0, so that the first
    // lit frame does not have to create them.
    property bool keepBloom: false

    Item {
        id: sceneRoot
        anchors.fill: parent
        visible: false
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: true
        Item {
            id: content
            width: parent.width; height: parent.height
        }
    }

    Bloom {
        id: bloom
        anchors.fill: parent
        source: sceneRoot
        veil: root.veil
        active: root.keepBloom || root.bloomK > 0
    }

    RawTexture { id: noiseTex; source: "builtin:noise"; nearest: true; repeat: true }
    RawTexture { id: flowTex; source: "asset:curl"; repeat: true }

    ShaderEffect {
        anchors.fill: parent
        property var scene: sceneRoot
        property var bloom: bloom.active ? bloom.result : sceneRoot
        property var blueNoiseTex: noiseTex
        property var flow: flowTex
        property point impulse: root.impulsePx
        property size canvas: Qt.size(3840, 2160)
        property vector4d shock: root.shock
        property real shockPx: Math.min(root.shockPx, 6)
        property vector4d haze: root.haze
        property real hazePx: Math.min(root.hazePx, 2)
        property size resolution: Qt.size(width, height)
        property size bloomTexel: bloom.resultTexel
        property real bloomK: root.bloomK
        property real transformMode: root.transformMode
        property real encoding: root.encoding
        property real headroom: root.headroom
        property real whiteScale: root.whiteScale
        property real bitDepth: root.bitDepth
        property real tick: root.tick % 4096
        property real gain: root.live ? 1 : 0
        fragmentShader: "qrc:/shaders/output.frag.qsb"
    }
}
