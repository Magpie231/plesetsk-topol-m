#version 440
// Final composite for every surface: energy-conserving bloom mix, AgX tone
// map, output encoding and blue-noise dither. Input and output are
// premultiplied. One transform is shared by all surfaces (CONTRACT 1.2).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 resolution;
    vec2 bloomTexel;     // 1 / size of the finest bloom level
    float bloomK;        // 0 .. 0.15, from the cues
    float transformMode; // 0 = AgX SDR, 1 = AgX with HDR headroom
    float encoding;      // 0 = sRGB OETF, 1 = extended linear sRGB (scRGB), 2 = scene-linear passthrough
    float headroom;      // HDR peak as a multiple of SDR white
    float whiteScale;    // scRGB value of SDR reference white
    float bitDepth;      // output bits per channel, for the dither amplitude
    float tick;          // 120 Hz tick counter
    float gain;          // 0 = dormant surface (fully transparent), 1 = live
    vec2 impulse;        // micro-impulse, canvas px (sub-pixel; CONTRACT 8)
    vec2 canvas;         // canvas size the pixel amounts refer to
    vec4 shock;          // centre x, centre y, ring radius, ring width (canvas px)
    float shockPx;       // peak radial displacement, <= 6 px (CONTRACT 3.4)
    vec4 haze;           // origin x, origin y, reach px, time s
    float hazePx;        // peak displacement, <= 2 px
};
layout(binding = 1) uniform sampler2D scene;
layout(binding = 2) uniform sampler2D bloom;
// The dither sampler must not be called `noise`: that is a reserved name in
// GLSL 150 (noise1..4), the OpenGL shader gets it renamed to `_noise`, Qt's
// lookup by name then fails and the sampler silently reads unit 0 (WO-018,
// qa/phase05/AUDIT.md). Bindings 3 and 4 stay as they are.
layout(binding = 3) uniform sampler2D flow;      // curl flow map; any texture when hazePx is 0
layout(binding = 4) uniform sampler2D blueNoiseTex;

vec4 tent(sampler2D s, vec2 uv, vec2 t)
{
    vec4 r = texture(s, uv) * 4.0;
    r += (texture(s, uv + vec2(-t.x, 0.0)) + texture(s, uv + vec2(t.x, 0.0))
        + texture(s, uv + vec2(0.0, -t.y)) + texture(s, uv + vec2(0.0, t.y))) * 2.0;
    r += texture(s, uv + vec2(-t.x, -t.y)) + texture(s, uv + vec2(t.x, -t.y))
       + texture(s, uv + vec2(-t.x,  t.y)) + texture(s, uv + vec2(t.x,  t.y));
    return r / 16.0;
}

// AgX base (Troy Sobotka), with the sigmoid fit by Benjamin Wrensch.
vec3 agxSigmoid(vec3 x)
{
    vec3 x2 = x * x, x4 = x2 * x2;
    return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232;
}
vec3 agx(vec3 v)
{
    const mat3 inset = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051,
                            0.0784335999999992, 0.878468636469772, 0.0784336,
                            0.0792237451477643, 0.0791661274605434, 0.879142973793104);
    const mat3 outset = mat3( 1.19687900512017, -0.0528968517574562, -0.0529716355144438,
                             -0.0980208811401368, 1.15190312990417, -0.0980434501171241,
                             -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
    const float minEv = -12.47393, maxEv = 4.026069;
    v = inset * max(v, vec3(0.0));
    v = clamp(log2(max(v, vec3(1e-10))), minEv, maxEv);
    v = agxSigmoid((v - minEv) / (maxEv - minEv));
    v = outset * v;
    return pow(max(v, vec3(0.0)), vec3(2.2));   // display-linear
}

vec3 srgbOetf(vec3 c)
{
    c = clamp(c, 0.0, 1.0);
    return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
}
vec3 srgbEotf(vec3 c)
{
    return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

// Where to read the scene for this output pixel. Only this surface's own
// buffer is bent; nothing behind the surface can be (CONTRACT 3.4).
vec2 displaced(vec2 uv)
{
    vec2 px = uv * canvas;
    vec2 off = -impulse;
    if (shockPx > 0.0) {
        vec2 d = px - shock.xy;
        float r = length(d);
        float ring = exp(-pow((r - shock.z) / max(shock.w, 1.0), 2.0));
        off -= (r > 1.0 ? d / r : vec2(0.0)) * shockPx * ring;
    }
    if (hazePx > 0.0) {
        // Convective shimmer over the collar: flow noise carried upward.
        vec2 d = (px - haze.xy) / max(haze.z, 1.0);
        float mask = exp(-d.x * d.x * 2.5) * smoothstep(0.15, -0.2, d.y) * smoothstep(-2.4, -0.6, d.y);
        vec2 n = texture(flow, px / 512.0 + vec2(0.0, haze.w * 0.9)).xy;
        off += n * hazePx * mask;
    }
    return uv + off / canvas;
}

void main()
{
    if (gain <= 0.0) {               // pre-created surface, dormant: alpha 0 (CONTRACT 5.1)
        fragColor = vec4(0.0);
        return;
    }
    vec2 suv = displaced(qt_TexCoord0);
    vec4 s = texture(scene, suv);
    if (bloomK > 0.0)
        s = mix(s, tent(bloom, qt_TexCoord0, bloomTexel), bloomK);

    if (encoding > 1.5) {            // scene-linear readback for the gates
        fragColor = s;
        return;
    }

    // Tone map the straight colour, then put the coverage back. Light that
    // is only added (premultiplied alpha below its colour: fire, spill,
    // bloom over nothing) has no coverage of its own, so its brightness
    // stands in for it; ordinary pixels are unaffected (c = a).
    float a = clamp(s.a, 0.0, 1.0);
    float c = max(a, min(max(max(s.r, s.g), s.b), 1.0));
    vec3 straight = c > 0.0 ? s.rgb / c : vec3(0.0);
    float h = transformMode > 0.5 ? max(headroom, 1.0) : 1.0;
    vec3 display = agx(straight / h) * h;          // display-linear, SDR white = 1

    // Spatiotemporal blue noise: R2 offset per tick, triangular PDF, one LSB
    // of the output depth, applied in the display-encoded domain.
    vec2 r2 = fract(tick * vec2(0.7548776662466927, 0.5698402909980532));
    // Wrapped here, not by the sampler: the tile must repeat whatever wrap
    // mode the texture ends up with.
    vec2 nuv = (mod(floor(qt_TexCoord0 * resolution) + floor(r2 * 256.0), 256.0) + 0.5) / 256.0;
    vec4 u = texture(blueNoiseTex, nuv) * 2.0 - 1.0;
    vec4 tpdf = sign(u) * (1.0 - sqrt(max(1.0 - abs(u), 0.0)));
    float lsb = 1.0 / (exp2(bitDepth) - 1.0);

    // Encode against SDR white so the dither sits in a perceptual domain for
    // both encodings. Values above 1 keep their slope.
    vec3 over = max(display - 1.0, 0.0);
    vec3 enc = srgbOetf(display) + over;
    float on = step(1e-6, c);
    vec4 outp = vec4(enc * c, a) + tpdf * lsb * vec4(vec3(on), step(1e-6, a));
    outp = max(outp, vec4(0.0));

    if (encoding > 0.5) {            // extended linear sRGB swap chain
        float oc = max(outp.a, min(max(max(outp.r, outp.g), outp.b), 1.0));
        vec3 e = oc > 0.0 ? outp.rgb / oc : vec3(0.0);
        vec3 lin = srgbEotf(min(e, vec3(1.0))) + max(e - 1.0, 0.0);
        outp.rgb = lin * whiteScale * oc;
    }
    fragColor = outp * qt_Opacity;
}
