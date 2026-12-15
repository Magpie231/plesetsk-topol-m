#version 440
// Side-monitor ambient spill: an analytic gradient from the edge that faces
// the hero output, scene-linear and premultiplied (CONTRACT 7.4). Its colour
// is the emitter's blackbody colour, not a fixed ramp.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 innerEdge;    // unit vector from the inner edge into the output, in uv
    float intensity;   // emitter light envelope, 0 .. 1
    float kelvin;
    float reach;       // falloff length as a fraction of the output
    vec4 lutColour;    // thermal LUT colour at the emitter's temperature; a = 0 when no LUT is loaded
};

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
    // Distance from the inner edge, 0 at the edge and 1 at the far side.
    vec2 uv = qt_TexCoord0;
    float d = innerEdge.x > 0.5 ? uv.x : innerEdge.x < -0.5 ? 1.0 - uv.x
            : innerEdge.y > 0.5 ? uv.y : 1.0 - uv.y;
    float f = exp(-d / max(reach, 1e-3)) * clamp(intensity, 0.0, 1.0);
    // With assets the colour is the thermal LUT's (CONTRACT 3.2); the analytic
    // blackbody is only the stand-in for a checkout without assets.
    vec3 tint = lutColour.a > 0.5 ? lutColour.rgb / max(max(lutColour.r, lutColour.g), max(lutColour.b, 1e-4))
                                  : blackbody(max(kelvin, 1700.0));
    fragColor = vec4(tint * f, f) * qt_Opacity;
}
