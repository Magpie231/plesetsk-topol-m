#version 440
// Light visibility for the fireball, at quarter resolution (CONTRACT 2.3):
// a march through the height field towards the light, at most 32 steps.
// The step pattern is fixed per pixel, so the result is stable in time.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 canvas;
    vec4 cam;
    vec2 pitch;
    vec4 emitter;
    float relight;
};
layout(binding = 1) uniform sampler2D hmm;

//#include "camera.glsl"

void main()
{
    if (relight <= 0.0) { fragColor = vec4(1.0); return; }
    vec2 px = qt_TexCoord0 * canvas;
    float h = texture(hmm, qt_TexCoord0).r;
    vec3 P = pointAtHeight(px, h, cam, pitch);
    vec3 toL = emitter.xyz - P;
    float dist = length(toL);
    vec3 L = toL / max(dist, 1e-3);
    float reach = max(dist - emitter.w, 0.0);
    // Interleaved offset, fixed in screen space.
    float jitter = fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715))));
    float vis = 1.0;
    const int STEPS = 32;
    for (int i = 0; i < STEPS; ++i) {
        float t = (float(i) + 0.5 + jitter) / float(STEPS);
        vec3 Q = P + L * (0.25 + reach * t * t);            // denser near the receiver
        if (Q.z <= 0.1) break;
        vec2 quv = projectCam(Q, cam) / canvas;
        if (quv.x < 0.0 || quv.x > 1.0 || quv.y < 0.0 || quv.y > 1.0) break;
        float sh = texture(hmm, quv).r;
        vec3 S = pointAtHeight(quv * canvas, sh, cam, pitch);
        // The visible surface at that pixel stands between the camera and Q,
        // and is tall enough to block the ray.
        float behind = Q.z - S.z;
        float qh = worldHeight(Q, cam, pitch);
        if (behind > 0.15 && behind < 4.0 && sh > qh + 0.05) vis = min(vis, 1.0 - smoothstep(0.05, 0.6, sh - qh));
    }
    fragColor = vec4(vis);
}
