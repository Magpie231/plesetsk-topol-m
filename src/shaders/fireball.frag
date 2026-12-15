#version 440
// Collar-level fireball (CONTRACT 3.2, Phase 7). Every colour is a thermal
// LUT lookup: hot at the core, cooling to the emitter's own temperature at
// the edge. Values exceed 1.0 linear at the core; bloom does the rest.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float intensity;     // the cue's light envelope, 0 .. 1
    float radiusFrac;    // emitter radius as a fraction of half this item
    float uCore;         // LUT coordinate at the core
    float uEdge;         // LUT coordinate at the edge (the emitter's kelvin)
    float lutPeak;
    float time;          // seconds since C00
    float gain;
};
layout(binding = 1) uniform sampler2D lut;
layout(binding = 2) uniform sampler2D curl;

void main()
{
    if (intensity <= 0.0) { fragColor = vec4(0.0); return; }
    vec2 p = (qt_TexCoord0 - 0.5) * 2.0 / max(radiusFrac, 1e-3);   // 1 = emitter radius
    // Convective turbulence: the flow map is scrolled upward and bends the radius.
    vec2 flow = texture(curl, qt_TexCoord0 * 1.7 + vec2(0.0, time * 0.55)).xy;
    float lump = texture(curl, qt_TexCoord0 * 3.1 + flow * 0.05 + vec2(time * 0.11, time * 0.83)).b;
    p += flow * 0.12;
    p.y *= 1.0 + 0.25 * step(p.y, 0.0);              // taller than wide, rising
    float r = length(p) * (0.78 + 0.5 * lump);
    float body = exp(-r * r * 1.9);
    float u = mix(uCore, uEdge, smoothstep(0.05, 1.05, r));
    vec3 radiance = texture(lut, vec2(u, 0.5)).rgb * lutPeak * gain * intensity * (0.25 + 1.6 * body);
    float a = (1.0 - smoothstep(0.75, 1.45, r)) * clamp(intensity * 4.0, 0.0, 1.0);
    fragColor = vec4(radiance * a, a) * qt_Opacity;
}
