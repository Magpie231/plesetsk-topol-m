#version 440
// 13-tap downsample (Jimenez, "Next Generation Post Processing in Call of
// Duty: Advanced Warfare", 2014). The weights sum to 1, so the mean is kept.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 srcTexel;   // 1 / source size
};
layout(binding = 1) uniform sampler2D source;

void main()
{
    vec2 uv = qt_TexCoord0;
    vec2 t = srcTexel;
    vec4 a = texture(source, uv + t * vec2(-2.0, -2.0));
    vec4 b = texture(source, uv + t * vec2( 0.0, -2.0));
    vec4 c = texture(source, uv + t * vec2( 2.0, -2.0));
    vec4 d = texture(source, uv + t * vec2(-2.0,  0.0));
    vec4 e = texture(source, uv);
    vec4 f = texture(source, uv + t * vec2( 2.0,  0.0));
    vec4 g = texture(source, uv + t * vec2(-2.0,  2.0));
    vec4 h = texture(source, uv + t * vec2( 0.0,  2.0));
    vec4 i = texture(source, uv + t * vec2( 2.0,  2.0));
    vec4 j = texture(source, uv + t * vec2(-1.0, -1.0));
    vec4 k = texture(source, uv + t * vec2( 1.0, -1.0));
    vec4 l = texture(source, uv + t * vec2(-1.0,  1.0));
    vec4 m = texture(source, uv + t * vec2( 1.0,  1.0));
    fragColor = e * 0.125
              + (a + c + g + i) * 0.03125
              + (b + d + f + h) * 0.0625
              + (j + k + l + m) * 0.125;
}
