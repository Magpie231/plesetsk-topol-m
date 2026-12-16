#version 440
// Collar-level fireball (CONTRACT 3.2, Phase 7). Every colour is a thermal
// LUT lookup: a temperature field runs from the LUT's hot end at the core,
// through its orange-yellow range in the body, to its deep orange at the rim. The field is sculpted by the curl flow
// map (lobed outline, rising billows, cooler creases between them), so the
// ball is never a flat disc. Values exceed 1.0 linear at the core; bloom does
// the rest.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float intensity;     // the cue's light envelope, 0 .. 1
    float radiusFrac;    // emitter radius as a fraction of half this item
    float uCore;         // LUT coordinate at the core
    float uEdge;         // LUT coordinate at the rim
    float lutPeak;
    float time;          // seconds since C00
    float gain;
    float fold;          // depth of the cooler creases, 0 .. 1
    float lobes;         // how far the outline departs from a circle, 0 .. 1
    float uBody;         // LUT coordinate of the body between rim and core
};
layout(binding = 1) uniform sampler2D lut;
layout(binding = 2) uniform sampler2D curl;

void main()
{
    if (intensity <= 0.0 || gain <= 0.0) { fragColor = vec4(0.0); return; }
    vec2 uv = qt_TexCoord0;
    vec2 p = (uv - 0.5) * 2.0 / max(radiusFrac, 1e-3);       // 1 = fireball radius
    p.y = -p.y;                                              // up is positive
    if (dot(p, p) > 8.4) { fragColor = vec4(0.0); return; }  // nothing reaches the item's corners

    // Convection: two octaves of the flow map, scrolled upward, bend the field.
    vec2 w1 = texture(curl, uv * 1.1 + vec2(0.0, time * 0.42)).xy;
    vec2 w2 = texture(curl, uv * 2.9 + w1 * 0.06 + vec2(time * 0.07, time * 0.78)).xy;
    // The overexposed core fans upward and fills the frame briefly.
    float flare = smoothstep(0.74, 1.0, intensity);
    vec2 q = p / (1.0 + 0.72 * flare) + (w1 * 0.26 + w2 * 0.09) * (1.0 - 0.52 * flare);
    q.y -= 0.16 * flare;
    // The ball sits on the apron: squashed below its centre, spreading there.
    q.y *= q.y < 0.0 ? mix(2.1, 1.45, flare) : 0.92;
    q.x /= 1.0 + 0.38 * (1.0 - smoothstep(-0.35, 0.35, p.y));

    // Billows: the flow map's height at three scales.
    float b1 = texture(curl, uv * 1.6 + w1 * 0.05 + vec2(0.31, time * 0.30)).b;
    float b2 = texture(curl, uv * 3.7 + w2 * 0.04 + vec2(time * 0.05, time * 0.52)).b;
    float b3 = texture(curl, uv * 7.9 + w1 * 0.03 + vec2(0.77, time * 0.66)).b;
    float rim = 1.0 + lobes * ((b1 - 0.5) * 0.85 + (b2 - 0.5) * 0.40);
    float r = length(q) / max(mix(rim, 1.0, 0.32 * flare), 0.3);

    // Temperature: 1 at the core, 0 at the rim.
    float T = clamp(1.0 - r * r, 0.0, 1.0);
    // Cooler creases where two billows meet; none inside the core.
    float crease = pow(1.0 - abs(2.0 * b2 - 1.0), 2.0) * 0.65 + pow(1.0 - abs(2.0 * b3 - 1.0), 3.0) * 0.35;
    T -= fold * (1.0 - 0.68 * flare) * crease * (1.0 - smoothstep(0.55, 0.95, T)) * smoothstep(0.20, 0.50, T) * 0.8;
    T = clamp(T, 0.0, 1.0) * mix(0.62, 1.0, clamp(intensity, 0.0, 1.0));

    // Rim: the LUT's deep orange at about its own brightness. Body: its
    // orange-yellow range, several times brighter. Core: its hot end.
    float u = mix(uEdge, uBody, smoothstep(0.35, 0.75, T));
    u = mix(u, uCore, smoothstep(0.70, 0.98, T));
    // Brightness climbs steeply towards the core, so that the tone mapper
    // leaves a band of saturated orange at the rim and in the creases.
    vec3 radiance = texture(lut, vec2(u, 0.5)).rgb * lutPeak * gain * (0.5 + 2.2 * smoothstep(0.0, 0.3, T) + 40.0 * pow(T, 5.0));
    // The first glow leaks through the dense cloud. Keep the brightest
    // folds visible while letting the six-way smoke shade the cooler rim.
    float reveal = smoothstep(0.04, 0.65, intensity);
    float a = smoothstep(0.04, 0.46, T) * reveal;
    a *= 1.0 - smoothstep(2.45, 2.89, length(p));
    radiance *= mix(0.08, 1.0, smoothstep(0.14, 0.61, T));
    fragColor = vec4(radiance * a, a) * qt_Opacity;
}
