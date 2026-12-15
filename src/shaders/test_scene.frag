#version 440
// Scene-linear, premultiplied calibration pattern for the scaffold tests. It
// is not scene content: it holds one soft analytic emitter, one hard-edged
// patch and one smooth ramp, so that bloom energy, HDR headroom, edges and
// banding can be measured before any asset exists.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 resolution;
    vec2 emitterPos;       // scene space S
    float emitterIntensity; // linear, may exceed 1
    float emitterRadiusPx;
    float kelvin;
};

// Planckian locus (Kim et al. approximation, 1667 K to 25000 K) to linear
// Rec.709, normalised to luminance 1.
vec3 blackbody(float T)
{
    float x;
    if (T < 4000.0) x = -0.2661239e9 / (T * T * T) - 0.2343589e6 / (T * T) + 0.8776956e3 / T + 0.179910;
    else            x = -3.0258469e9 / (T * T * T) + 2.1070379e6 / (T * T) + 0.2226347e3 / T + 0.240390;
    float y;
    if (T < 2222.0)      y = -1.1063814 * x * x * x - 1.34811020 * x * x + 2.18555832 * x - 0.20219683;
    else if (T < 4000.0) y = -0.9549476 * x * x * x - 1.37418593 * x * x + 2.09137015 * x - 0.16748867;
    else                 y =  3.0817580 * x * x * x - 5.87338670 * x * x + 3.75112997 * x - 0.37001483;
    vec3 XYZ = vec3(x / y, 1.0, (1.0 - x - y) / y);
    const mat3 toRgb = mat3( 3.2404542, -0.9692660,  0.0556434,
                            -1.5371385,  1.8760108, -0.2040259,
                            -0.4985314,  0.0415560,  1.0572252);
    return max(toRgb * XYZ, vec3(0.0));
}

void main()
{
    vec2 px = qt_TexCoord0 * resolution;
    vec4 c = vec4(0.0);

    // Smooth ramp, 0 to 0.25 linear across the top band
    if (qt_TexCoord0.y < 0.12)
        c = vec4(vec3(qt_TexCoord0.x * 0.25), 1.0);

    // Hard-edged neutral patch
    vec2 q = abs(qt_TexCoord0 - vec2(0.2, 0.5));
    if (q.x < 0.05 && q.y < 0.05)
        c = vec4(vec3(0.5), 1.0);

    // Soft emitter, premultiplied with coverage equal to its falloff
    float d = length(px - emitterPos * resolution) / max(emitterRadiusPx, 1.0);
    float f = exp(-d * d);
    vec4 e = vec4(blackbody(kelvin) * emitterIntensity * f, f);
    c = e + c * (1.0 - e.a);

    fragColor = c * qt_Opacity;
}
