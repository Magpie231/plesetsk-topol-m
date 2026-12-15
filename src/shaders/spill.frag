#version 440
// Radial light spill over the desktop (Phase 8): light is only added
// (premultiplied alpha 0), so windows below keep their content. The colour
// is the thermal LUT at the emitter's temperature.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 canvas;
    vec2 centre;         // emitter, canvas px
    float radiusPx;
    float intensity;
    float uEmitter;
    float lutPeak;
    float gain;
};
layout(binding = 1) uniform sampler2D lut;

void main()
{
    if (intensity <= 0.0) { fragColor = vec4(0.0); return; }
    float d = length(qt_TexCoord0 * canvas - centre) / max(radiusPx, 1.0);
    float f = intensity * gain / (1.0 + d * d);
    fragColor = vec4(texture(lut, vec2(uEmitter, 0.5)).rgb * lutPeak * f, 0.0) * qt_Opacity;
}
