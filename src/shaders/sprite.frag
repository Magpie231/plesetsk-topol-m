#version 440
// One isolated plate drawn through a homography, with shutter blur and the
// same PBR relighting as the pad (CONTRACT 2.2, 3.5, 7.2). Used for the lid
// (projective hinge), the guard, the hull, the sabot strips and the toggle.
//   hNow  : output pixel -> plate pixel at the end of the exposure
//   hOpen : the same when the shutter opened (180 degree shutter, 1/240 s)
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 itemRect;       // this item's rectangle in canvas pixels
    mat4 hNow;
    mat4 hOpen;
    vec4 texRect;        // the plate pixels the textures cover: x, y, w, h
    float taps;          // 1 = no blur, up to 12
    float weight;        // blend weight / opacity
    vec4 plane;          // (n, d) in camera space, for the surface position
    mat4 nrot;           // plate normal (camera space, as stored) -> current pose
    vec4 cam;
    vec2 pitch;
    float relight;
    vec4 emitter;
    vec4 emitterCol;
    vec4 apronTint;      // mean straight colour of the apron, for the bounce
    vec4 clipEllipse;    // cx, cy, rx, ry of the collar rim (canvas px)
    float clipOn;        // > 0.5: nothing shows below the rim's front arc
    float emissive;      // gain of the plate's own colour where its emissive map is set (0 = the map is not an emissive map)
    float ambient;       // scale baked skylight independently of direct illumination
    float solid;         // 1 = the plate is a solid slab: a light behind its plane does not reach the visible face
};
layout(binding = 1) uniform sampler2D albedo;
layout(binding = 2) uniform sampler2D nra;
layout(binding = 3) uniform sampler2D hmm;

//#include "camera.glsl"
//#include "pbr.glsl"

vec2 plateUv(mat4 h, vec2 px)
{
    vec3 q = mat3(h) * vec3(px, 1.0);
    return (q.xy / q.z - texRect.xy) / texRect.zw;
}

vec4 tap(sampler2D s, vec2 uv)
{
    // Outside the plate there is nothing; no clamped edge is smeared.
    vec2 inside = step(vec2(0.0), uv) * step(uv, vec2(1.0));
    return texture(s, uv) * inside.x * inside.y;
}

void main()
{
    vec2 px = itemRect.xy + qt_TexCoord0 * itemRect.zw;
    if (clipOn > 0.5) {
        float u = clamp((px.x - clipEllipse.x) / clipEllipse.z, -1.0, 1.0);
        if (px.y > clipEllipse.y + clipEllipse.w * sqrt(1.0 - u * u)) discard;
    }
    vec2 uv = plateUv(hNow, px);
    vec4 c = vec4(0.0);
    int n = int(clamp(taps, 1.0, 12.0));
    if (n <= 1) {
        c = tap(albedo, uv);
    } else {
        // Velocity blur: equal-weight samples across the exposure.
        vec2 uv0 = plateUv(hOpen, px);
        for (int i = 0; i < n; ++i)
            c += tap(albedo, mix(uv0, uv, (float(i) + 0.5) / float(n)));
        c /= float(n);
    }
    if (c.a <= 0.0) { fragColor = vec4(0.0); return; }

    vec3 colour = c.rgb * ambient;
    vec4 data = tap(hmm, uv);
    if (relight > 0.0) {
        vec4 nr = tap(nra, uv);
        vec3 base = c.rgb / c.a;
        vec3 r = camRay(px, cam);
        vec3 P = r * (plane.w / dot(plane.xyz, r));
        vec3 N = normalize(mat3(nrot) * plateNormalToCam(nr.xy));
        vec3 V = normalize(-P);
        float matid = floor(data.b + 0.5);
        vec3 lit = sphereLight(P, N, V, emitter, emitterCol.rgb, base, nr.b, data.g, dielectricF0(matid));
        // A solid slab hides a light on its far side from every facet of the
        // face we see, whatever the facet's own normal (ribs, bolts). The
        // share of the light's sphere on the viewer's side of the plane counts.
        float side = (dot(plane.xyz, emitter.xyz) - plane.w) * sign(-plane.w);
        lit *= mix(1.0, smoothstep(-emitter.w, emitter.w, side), solid);
        // Bounce from the lit apron under the plate (analytic: the apron
        // point below it as a small Lambert emitter).
        vec3 up = upInCam(pitch);
        float h = worldHeight(P, cam, pitch);
        vec3 G = P - up * h;
        vec3 toL = emitter.xyz - G;
        float d = max(length(toL), 1e-3);
        float sr = min(emitter.w / d, 1.0);
        vec3 apron = apronTint.rgb * emitterCol.rgb * (sr * sr * max(dot(up, toL / d), 0.0));
        lit += base * (1.0 - data.g) * apron * clamp(0.35 - 0.65 * dot(N, up), 0.0, 1.0) * nr.a;
        colour += lit * c.a;
    }
    colour += c.rgb * emissive * data.a;
    fragColor = vec4(colour, c.a) * weight * qt_Opacity;
}
