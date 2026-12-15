#version 440
// 3x3 tent upsample of the coarser level, plus this level's own share:
//   U_k = weight * D_k + coarseScale * tent(U_{k+1})
// The layer weights sum to 1 over the whole chain, so the chain returns an
// image with the same total energy as the scene (CONTRACT 3.3).
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 coarseTexel;  // 1 / coarser level size
    float weight;      // this level's layer weight
    float coarseScale; // weight applied to the coarser input (1 inside the chain)
};
layout(binding = 1) uniform sampler2D coarse;
layout(binding = 2) uniform sampler2D level;

vec4 tent(sampler2D s, vec2 uv, vec2 t)
{
    vec4 r = texture(s, uv) * 4.0;
    r += (texture(s, uv + vec2(-t.x, 0.0)) + texture(s, uv + vec2(t.x, 0.0))
        + texture(s, uv + vec2(0.0, -t.y)) + texture(s, uv + vec2(0.0, t.y))) * 2.0;
    r += texture(s, uv + vec2(-t.x, -t.y)) + texture(s, uv + vec2(t.x, -t.y))
       + texture(s, uv + vec2(-t.x,  t.y)) + texture(s, uv + vec2(t.x,  t.y));
    return r / 16.0;
}

void main()
{
    fragColor = weight * texture(level, qt_TexCoord0) + coarseScale * tent(coarse, qt_TexCoord0, coarseTexel);
}
