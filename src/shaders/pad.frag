#version 440
// Base scene of the widget surface (CONTRACT 7.1): P00 sky under P02 pad,
// idle micro-life, PBR relighting from the fireball and plume, the capped
// fog, and the borderless vignette. Scene-linear, premultiplied output.
// Every texel is linear already (see src/app/assets.h); nothing is decoded
// here. Architecture comes only from the plates (Ban List 1).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 canvas;         // plate size in pixels
    vec4 cam;            // focal, principal x, principal y, camera height
    vec2 pitch;          // cos, sin
    float idleTime;      // seconds; steps at the idle redraw rate
    float microLife;     // 0 = off (QA stills), 1 = on
    float relight;       // 0 = idle, no lights are evaluated
    vec4 emitter;        // camera-space position, radius m
    vec4 emitterCol;     // linear radiance from the thermal LUT
    vec4 l1; vec4 l2; vec4 l3; vec4 l4; vec4 l5; vec4 l6; vec4 l7; vec4 l8;
    vec4 c1; vec4 c2; vec4 c3; vec4 c4; vec4 c5; vec4 c6; vec4 c7; vec4 c8;
    vec4 fogCol;         // rgb from the LUT's cold end, a = amount (already capped)
    vec4 vignette;       // feather width as a fraction of the frame: left/right, top, bottom; w = 1 to enable
    float debugView;     // 0 normal, 1 material ids, 2 shadow, 3 bounce
    float treeZ;         // m: how far ahead of the camera the treeline stands; 0 = unknown
};
layout(binding = 1) uniform sampler2D sky;
layout(binding = 2) uniform sampler2D albedo;
layout(binding = 3) uniform sampler2D nra;      // normal x, normal y, roughness, ao
layout(binding = 4) uniform sampler2D hmm;      // height m, metalness, material id, shadow-catcher
layout(binding = 5) uniform sampler2D shadow;   // quarter-resolution light visibility
layout(binding = 6) uniform sampler2D bounce;   // blurred lit-apron radiance
layout(binding = 7) uniform sampler2D curl;     // flow x, flow y, erosion height

//#include "camera.glsl"
//#include "pbr.glsl"

void main()
{
    vec2 uv = qt_TexCoord0;
    vec2 px = uv * canvas;
    vec4 data = texture(hmm, uv);
    float matid = floor(data.b + 0.5);

    // ---- Idle micro-life: sub-pixel, slow, deterministic in idleTime ----
    vec2 padUv = uv;
    float skyGain = 1.0;
    vec3 shimmer = vec3(0.0);
    if (microLife > 0.5) {
        if (abs(matid - 8.0) < 0.5) {
            // Canopy sway: tops move more than trunks; at most 1.6 px.
            vec2 gust = texture(curl, uv * vec2(2.0, 3.0) + vec2(idleTime * 0.013, idleTime * 0.004)).xy;
            float reach = clamp(data.r / 9.0, 0.0, 1.0);
            padUv.x += (gust.x * 1.6 * reach) / canvas.x;
            padUv.y += (gust.y * 0.5 * reach) / canvas.y;
        }
        // Overcast drift: a very low-contrast moving density, 2.5 % peak to peak.
        skyGain = 1.0 + 0.025 * (texture(curl, uv * vec2(0.9, 1.7) + vec2(idleTime * 0.0035, 0.0)).b - 0.5);
        if (abs(matid - 1.0) < 0.5) {
            // Wet film: a zero-mean ripple in the sky's reflection.
            float ripple = texture(curl, uv * vec2(24.0, 60.0) + vec2(idleTime * 0.021, idleTime * 0.009)).x;
            shimmer = texture(sky, vec2(uv.x, 0.35)).rgb * 0.02 * ripple;
        }
    }

    vec4 pad = texture(albedo, padUv);
    vec4 skyC = texture(sky, uv);
    skyC.rgb *= skyGain;
    vec3 colour = pad.rgb + shimmer * pad.a + skyC.rgb * (1.0 - pad.a);

    // ---- Relighting (CONTRACT 2.2, 2.3) ----
    if (relight > 0.0 && pad.a > 0.0 && matid > 0.5 && matid < 10.5) {
        vec4 n = texture(nra, uv);
        vec3 base = pad.rgb / pad.a;
        vec3 P = pointAtHeight(px, data.r, cam, pitch);
        // Foliage stands near the camera's own height, where placing a pixel
        // by its baked height is ill-conditioned (a tree could land anywhere
        // from the apron to the horizon). The treeline is a wall of trees at
        // one known distance: nothing of that material is further than that.
        if (treeZ > 0.0 && abs(matid - 8.0) < 0.5) {
            vec3 r = camRay(px, cam);
            float ahead = pitch.y * r.y + pitch.x * r.z;          // world forward per unit of ray
            float tWall = treeZ / max(ahead, 1e-3);
            float tHere = length(P) / length(r);
            if (tHere > tWall || tHere <= 0.051) P = r * tWall;
        }
        vec3 N = plateNormalToCam(n.xy);
        vec3 V = normalize(-P);
        float rough = n.b, metal = data.g, f0 = dielectricF0(matid);
        float vis = texture(shadow, uv).r;
        vec3 lit = sphereLight(P, N, V, emitter, emitterCol.rgb, base, rough, metal, f0) * vis;
        float plumeVis = 0.5 + 0.5 * vis;
        lit += sphereLight(P, N, V, l1, c1.rgb, base, rough, metal, f0) * plumeVis;
        lit += sphereLight(P, N, V, l2, c2.rgb, base, rough, metal, f0) * plumeVis;
        lit += sphereLight(P, N, V, l3, c3.rgb, base, rough, metal, f0) * plumeVis;
        lit += sphereLight(P, N, V, l4, c4.rgb, base, rough, metal, f0) * plumeVis;
        lit += sphereLight(P, N, V, l5, c5.rgb, base, rough, metal, f0) * plumeVis;
        lit += sphereLight(P, N, V, l6, c6.rgb, base, rough, metal, f0) * plumeVis;
        lit += sphereLight(P, N, V, l7, c7.rgb, base, rough, metal, f0) * plumeVis;
        lit += sphereLight(P, N, V, l8, c8.rgb, base, rough, metal, f0) * plumeVis;

        // One indirect bounce: the lit apron under a raised receiver lights
        // it from below. The apron itself does not receive it.
        vec3 up = upInCam(pitch);
        vec2 footUv = projectCam(P - up * max(data.r, 0.0), cam) / canvas;
        vec3 apron = texture(bounce, clamp(footUv, 0.0, 1.0)).rgb;
        float raised = smoothstep(0.08, 0.6, data.r) * step(2.5, matid);
        float facing = clamp(0.35 - 0.65 * dot(N, up), 0.0, 1.0);
        lit += base * (1.0 - metal) * apron * raised * facing * n.a;

        colour += lit * pad.a;
        if (debugView > 2.5) colour = apron;
        else if (debugView > 1.5) colour = vec3(vis);
    }
    if (debugView > 0.5 && debugView < 1.5)
        colour = vec3(matid == 1.0 ? 1.0 : 0.15, matid == 2.0 ? 0.6 : 0.1, matid / 11.0);

    // Capped fog between camera and background (CONTRACT 3.3): the amount
    // never exceeds 0.15, so at least 85 % of the edge contrast survives.
    colour = mix(colour, fogCol.rgb, min(fogCol.a, 0.15) * smoothstep(0.30, 0.62, 1.0 - uv.y));

    float a = 1.0;
    if (vignette.w > 0.5) {
        a = smoothstep(0.0, vignette.x, uv.x) * smoothstep(0.0, vignette.x, 1.0 - uv.x)
          * smoothstep(0.0, vignette.y, uv.y) * smoothstep(0.0, vignette.z, 1.0 - uv.y);
    }
    fragColor = vec4(colour * a, a) * qt_Opacity;
}
