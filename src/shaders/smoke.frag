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
    vec4 skyTop;         // zenith sky radiance from P00_sky; a = ambient gain
    vec4 skyHorizon;     // horizon sky radiance from P00_sky
    vec4 smokeAlbedo;    // neutral grey leaning to the LUT's smoke end
    float fireScatter;   // share of the fireball's light scattered towards the camera
    float emissiveGain;
    float lutPeak;
    float crease;        // 0 .. 1: how dark the folds between billows are
    vec4 gasMotion;       // drift, lift, roll, expansion
    float relief;        // strength of the billow relief shading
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

// Backtrace two counter-rotating eddies in screen space, so hot gas
// rolls up even when the underlying flipbook is rotated.
vec2 vortex(vec2 d)
{
    return vec2(-d.y, d.x) * exp2(-58.0 * dot(d, d));
}

void main()
{
    if (alpha <= 0.0) { fragColor = vec4(0.0); return; }
    float cr = cos(turn), sr = sin(turn);
    vec2 q = qt_TexCoord0 - 0.5;
    float support = 1.0 - smoothstep(0.27, 0.49, length(q));
    vec2 pair = vortex(q - vec2(0.15, -0.09)) - vortex(q - vec2(-0.15, -0.09));
    q -= support * (vec2(gasMotion.x, -gasMotion.y) + gasMotion.z * pair + gasMotion.w * q);
    vec2 uv = vec2(cr * q.x + sr * q.y, -sr * q.x + cr * q.y) + 0.5;
    // Advect the lookup with the curl flow, drifting with time.
    vec2 flow = texture(curl, uv * 1.3 + vec2(seed * 7.0, seed * 3.0) + vec2(0.0, time * 0.05)).xy;
    vec2 uv0 = uv;                       // the slice as it stands, for the billows
    uv += flow * 0.010;                  // a gentle drift of the baked cloud itself
    float edge = smoothstep(0.0, 0.08, min(min(uv.x, uv.y), min(1.0 - uv.x, 1.0 - uv.y)));

    float f0 = floor(frame), ft = frame - f0;
    vec4 a0 = texture(rlt, cellUv(f0, uv)), a1 = texture(rlt, cellUv(f0 + 1.0, uv));
    vec4 A = mix(a0, a1, ft);

    // Erosion: thin smoke breaks up where the height map is low.
    float h = texture(curl, uv0 * 1.3 + vec2(seed * 5.0, time * 0.03)).b;
    // Soot is optically thick: the slice is opaque a short way inside its
    // outline, and the outline itself is broken into billows by the height map.
    // A thinning slice (alpha below 1) erodes from its thin parts first.
    float thin = 1.0 - alpha;
    float density = smoothstep(0.10, 0.42 + 0.25 * thin, A.a - (0.20 + 0.85 * thin) * (1.0 - h)) * edge;
    // The outline is a ring of round billows, not the atlas's wisps: a disc
    // inside the baked cloud whose radius swells and dips with the height map.
    vec2 c = uv0 - vec2(0.5, 0.52);
    vec2 radial = c * inversesqrt(max(dot(c, c), 0.0001));
    float bump = texture(curl, radial * 0.36 + vec2(seed * 9.0, seed * 4.0 + time * 0.06)).b
               + 0.5 * texture(curl, uv0 * 2.6 + vec2(seed * 2.0, seed * 6.0)).b;
    float reach = mix(0.20, 0.36, smoothstep(0.0, 7.0, frame)) * (0.66 + 0.52 * bump / 1.5);
    // A soft fringe of entrained wisps survives outside the dense centre.
    float fringe = 0.025 + 0.065 * thin;
    density *= 1.0 - smoothstep(reach - 0.05, reach + fringe, length(c));
    // Most of a slice is empty: stop before the lighting lookups.
    if (density * alpha < 1.0 / 1024.0) { fragColor = vec4(0.0); return; }
    vec4 b0 = texture(bbf, cellUv(f0, uv)), b1 = texture(bbf, cellUv(f0 + 1.0, uv));
    vec4 B = mix(b0, b1, ft);

    // Six-way lighting. The slice may be rotated; bring each light with it.
    vec3 L = normalize(vec3(cr * lightDir.x - sr * lightDir.y, sr * lightDir.x + cr * lightDir.y, lightDir.z));
    vec3 w2 = L * L;
    float fire = w2.x * (L.x > 0.0 ? A.r : A.g) + w2.y * (L.y > 0.0 ? A.b : B.r) + w2.z * (L.z > 0.0 ? B.b : B.g);
    // The zenith, in slice space: (0, 1) turned with the slice.
    vec2 up = vec2(-sr, cr);
    vec2 u2 = up * up;
    float zenith = u2.x * (up.x > 0.0 ? A.r : A.g) + u2.y * (up.y > 0.0 ? A.b : B.r);
    float around = (A.r + A.g + A.b + B.r + B.g + B.b) / 6.0;

    // Billows: the height map as relief. A slope that faces a light gets more
    // of it, the slope behind gets less, and the folds between billows (the
    // low parts) see less of every light.
    vec2 hu = uv0 * 0.95 + vec2(seed * 3.0, seed * 11.0 + time * 0.015);
    float hc = texture(curl, hu).b;
    vec2 g = vec2(texture(curl, hu + vec2(0.02, 0.0)).b - hc, texture(curl, hu + vec2(0.0, 0.02)).b - hc) * 25.0;
    vec2 gu = vec2(g.x, -g.y);                                   // slope with y up, in slice space
    float reliefSky = clamp(1.0 - relief * dot(gu, up), 0.25, 1.9);
    float reliefFire = clamp(1.0 - relief * dot(gu, L.xy), 0.15, 2.2);
    float open = 1.0 - crease * (1.0 - smoothstep(0.15, 0.65, hc));

    // Cooled smoke has no colour of its own: it scatters what reaches it
    // (CONTRACT 3.1, v1.10). The overcast sky arrives mostly from the zenith
    // (the map facing it) and a little from all round; the fireball arrives
    // through the map facing it. The albedo is a dark soot grey leaning to the
    // thermal LUT's smoke end; both sky colours are measured from P00_sky.
    vec3 skyIn = (skyTop.rgb * zenith * 0.8 + skyHorizon.rgb * around * 0.2) * reliefSky;
    vec3 fireIn = lightCol.rgb * (fire * fire) * reliefFire * lit * fireScatter;
    // Preserve deep folds under the cap while softer skylight reaches
    // the thin edges. Scattered firelight warms the dense lower banks.
    vec3 colour = smokeAlbedo.rgb * open * (skyIn * skyTop.a * (1.0 - 0.28 * density) + fireIn);
    // Incandescent inner folds: the baked thermal age, pulled cold as the slice cools.
    float u = mix(1.0, B.a, heat);
    colour += texture(lut, vec2(u, 0.5)).rgb * lutPeak * heat * (1.0 - B.a) * emissiveGain;

    float a = density * mix(alpha, 1.0, 0.45 * (1.0 - thin * thin));
    fragColor = vec4(colour * a, a) * qt_Opacity;
}
