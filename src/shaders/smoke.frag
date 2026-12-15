#version 440
// One smoke volume slice, lit with six-way lightmaps (CONTRACT 3.1, model 1).
// The atlases hold, per flipbook cell, how much light reaches the visible
// smoke from the right, left, top, bottom, back and front; density is the
// alpha; the emissive map is a thermal-LUT coordinate (0 hot, 1 cold).
// Curl flow advects the lookup and its height map erodes the density.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 grid;           // columns, rows
    float frame;         // fractional cell index, row-major
    float cells;
    float turn;          // radians
    float alpha;
    float heat;          // 0 .. 1 strength of the emissive term
    float lit;           // 0 .. 1 how much fireball light reaches this slice
    float seed;
    float time;
    vec4 lightDir;       // towards the fireball in slice space: right, up, towards the viewer
    vec4 lightCol;       // fireball radiance (from the LUT)
    vec4 ambientCol;     // overcast sky radiance
    float coldU;         // LUT coordinate of cooled smoke
    float lutPeak;
};
layout(binding = 1) uniform sampler2D rlt;    // right, left, top, density
layout(binding = 2) uniform sampler2D bbf;    // bottom, back, front, thermal age
layout(binding = 3) uniform sampler2D lut;
layout(binding = 4) uniform sampler2D curl;

vec2 cellUv(float index, vec2 uv)
{
    float i = clamp(floor(index + 0.5), 0.0, cells - 1.0);
    vec2 cell = vec2(mod(i, grid.x), floor(i / grid.x));
    // Stay half a texel inside the cell: bilinear taps never cross into a neighbour.
    vec2 inset = vec2(0.5) / vec2(256.0);
    return (cell + clamp(uv, inset, 1.0 - inset)) / grid;
}

void main()
{
    if (alpha <= 0.0) { fragColor = vec4(0.0); return; }
    float cr = cos(turn), sr = sin(turn);
    vec2 q = qt_TexCoord0 - 0.5;
    vec2 uv = vec2(cr * q.x + sr * q.y, -sr * q.x + cr * q.y) + 0.5;
    // Advect the lookup with the curl flow, drifting with time.
    vec2 flow = texture(curl, uv * 1.3 + vec2(seed * 7.0, seed * 3.0) + vec2(0.0, time * 0.05)).xy;
    uv += flow * 0.035;
    float edge = smoothstep(0.0, 0.08, min(min(uv.x, uv.y), min(1.0 - uv.x, 1.0 - uv.y)));

    float f0 = floor(frame), ft = frame - f0;
    vec4 a0 = texture(rlt, cellUv(f0, uv)), a1 = texture(rlt, cellUv(f0 + 1.0, uv));
    vec4 A = mix(a0, a1, ft);

    // Erosion: thin smoke breaks up where the height map is low.
    float h = texture(curl, uv * 2.1 + vec2(seed * 5.0, time * 0.03)).b;
    float density = clamp((A.a - 0.22 * (1.0 - h)) / 0.78, 0.0, 1.0) * edge;
    // Most of a slice is empty: stop before the lighting lookups.
    if (density * alpha < 1.0 / 1024.0) { fragColor = vec4(0.0); return; }
    vec4 b0 = texture(bbf, cellUv(f0, uv)), b1 = texture(bbf, cellUv(f0 + 1.0, uv));
    vec4 B = mix(b0, b1, ft);

    // Six-way lighting. The slice may be rotated; bring the light with it.
    vec3 L = normalize(vec3(cr * lightDir.x - sr * lightDir.y, sr * lightDir.x + cr * lightDir.y, lightDir.z));
    vec3 w2 = L * L;
    float fire = w2.x * (L.x > 0.0 ? A.r : A.g) + w2.y * (L.y > 0.0 ? A.b : B.r) + w2.z * (L.z > 0.0 ? B.b : B.g);
    float skyLight = 0.55 * A.b + 0.15 * (A.r + A.g + B.b);      // overcast: mostly from above

    vec3 cold = texture(lut, vec2(coldU, 0.5)).rgb * lutPeak;    // cooled smoke as the reference shows it
    float coldY = max(dot(cold, vec3(0.2126, 0.7152, 0.0722)), 1e-4);
    vec3 scatter = cold / coldY;                                 // its chromaticity, as a scattering tint
    vec3 colour = cold * (0.55 + 0.9 * skyLight) * (ambientCol.rgb / max(ambientCol.a, 1e-4))
                + scatter * lightCol.rgb * fire * lit * 0.5;
    // Incandescent inner folds: the baked thermal age, pulled cold as the slice cools.
    float u = mix(1.0, B.a, heat);
    colour += texture(lut, vec2(u, 0.5)).rgb * lutPeak * heat * (1.0 - B.a) * 1.4;

    float a = density * alpha;
    fragColor = vec4(colour * a, a) * qt_Opacity;
}
