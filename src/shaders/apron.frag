#version 440
// Diffuse radiance of the lit apron (concrete and water film only), at
// quarter resolution. Blurred, it is the secondary emitter for the one
// indirect bounce of CONTRACT 2.3.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 canvas;
    vec4 cam;
    vec2 pitch;
    vec4 emitter;
    vec4 emitterCol;
    float relight;
};
layout(binding = 1) uniform sampler2D albedo;
layout(binding = 2) uniform sampler2D nra;
layout(binding = 3) uniform sampler2D hmm;
layout(binding = 4) uniform sampler2D shadow;

//#include "camera.glsl"
//#include "pbr.glsl"

void main()
{
    fragColor = vec4(0.0, 0.0, 0.0, 1.0);
    if (relight <= 0.0) return;
    vec4 data = texture(hmm, qt_TexCoord0);
    float matid = floor(data.b + 0.5);
    vec4 pad = texture(albedo, qt_TexCoord0);
    if (matid < 0.5 || matid > 2.5 || pad.a <= 0.0) return;
    vec3 P = pointAtHeight(qt_TexCoord0 * canvas, data.r, cam, pitch);
    vec3 N = plateNormalToCam(texture(nra, qt_TexCoord0).xy);
    vec3 toL = emitter.xyz - P;
    float d = max(length(toL), 1e-3);
    float sr = min(emitter.w / d, 1.0);
    float e = PI * sr * sr * max(dot(N, toL / d), 0.0) * texture(shadow, qt_TexCoord0).r;
    fragColor = vec4(pad.rgb / pad.a / PI * emitterCol.rgb * e, 1.0);
}
