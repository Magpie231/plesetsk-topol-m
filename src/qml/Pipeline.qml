// Shared render chain for every surface: scene (linear RGBA16F, premultiplied)
// -> bloom -> AgX -> output encoding -> blue-noise dither.
import QtQuick
import Ptm.Native

Item {
    id: root
    default property alias sceneContent: sceneRoot.data
    property real bloomK: 0
    property real veil: 0
    property int tick: 0
    property int transformMode: 0     // 0 SDR, 1 HDR
    property int encoding: 0          // 0 sRGB, 1 scRGB, 2 scene-linear passthrough
    property real headroom: 4.0
    property real whiteScale: 1.0
    property int bitDepth: 8

    Item {
        id: sceneRoot
        anchors.fill: parent
        visible: false
        layer.enabled: true
        layer.format: ShaderEffectSource.RGBA16F
        layer.smooth: true
    }

    Bloom {
        id: bloom
        anchors.fill: parent
        source: sceneRoot
        veil: root.veil
        active: root.bloomK > 0
    }

    RawTexture { id: noise; source: "builtin:noise"; nearest: true; repeat: true }

    ShaderEffect {
        anchors.fill: parent
        property var scene: sceneRoot
        property var bloom: bloom.active ? bloom.result : sceneRoot
        property var noise: noise
        property size resolution: Qt.size(width, height)
        property size bloomTexel: bloom.resultTexel
        property real bloomK: bloom.active ? root.bloomK : 0
        property real transformMode: root.transformMode
        property real encoding: root.encoding
        property real headroom: root.headroom
        property real whiteScale: root.whiteScale
        property real bitDepth: root.bitDepth
        property real tick: root.tick % 4096
        fragmentShader: "qrc:/shaders/output.frag.qsb"
    }
}
