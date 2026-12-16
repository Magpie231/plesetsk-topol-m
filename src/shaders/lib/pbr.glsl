// Microfacet shading (CONTRACT 2.2): GGX normal distribution, height-
// correlated Smith visibility, Schlick Fresnel, Lambert diffuse scaled by
// (1 - F)(1 - metalness). The fireball and the plume are sphere lights
// evaluated with the representative-point method, energy-normalised.
const float PI = 3.14159265358979;

float D_GGX(float NdotH, float a)
{
    float a2 = a * a;
    float d = NdotH * NdotH * (a2 - 1.0) + 1.0;
    return a2 / (PI * d * d);
}

float V_SmithGGXCorrelated(float NdotV, float NdotL, float a)
{
    float a2 = a * a;
    float gv = NdotL * sqrt(NdotV * NdotV * (1.0 - a2) + a2);
    float gl = NdotV * sqrt(NdotL * NdotL * (1.0 - a2) + a2);
    return 0.5 / max(gv + gl, 1e-5);
}

vec3 F_Schlick(vec3 f0, float VdotH) { return f0 + (1.0 - f0) * pow(clamp(1.0 - VdotH, 0.0, 1.0), 5.0); }

// Dielectric F0 by material id (CONTRACT 2.1): the water film is 0.02,
// every other dielectric 0.04. Metals use their base colour.
float dielectricF0(float matid) { return abs(matid - 1.0) < 0.5 ? 0.02 : 0.04; }

// Radiance leaving P towards V from one sphere light.
//   light = (position in camera space, radius m), radiance = its linear RGB radiance
//   base  = straight linear base colour
const float kCoreOverMean = 4.0;   // brightest part of the fireball over its mean radiance

vec3 sphereLight(vec3 P, vec3 N, vec3 V, vec4 light, vec3 radiance, vec3 base, float rough, float metal, float f0d)
{
    vec3 toL = light.xyz - P;
    float d = max(length(toL), 1e-3);
    vec3 L = toL / d;
    float sr = min(light.w / d, 1.0);
    float solid = PI * sr * sr;                               // projected solid angle of the sphere
    float NdotL = max(dot(N, L), 0.0);
    vec3 f0 = mix(vec3(f0d), base, metal);

    // Representative point: the point of the sphere nearest the mirror ray.
    vec3 R = reflect(-V, N);
    vec3 centreToRay = dot(toL, R) * R - toL;
    vec3 rep = toL + centreToRay * clamp(light.w / max(length(centreToRay), 1e-4), 0.0, 1.0);
    vec3 Ls = normalize(rep);
    float a = max(rough * rough, 0.0025);
    float aWide = clamp(a + light.w / (3.0 * d), 0.0, 1.0);
    float energy = (a / aWide) * (a / aWide);                 // keeps the widened lobe's energy

    vec3 H = normalize(V + Ls);
    float NdotV = max(dot(N, V), 1e-3);
    float NdotLs = max(dot(N, Ls), 0.0);
    vec3 F = F_Schlick(f0, max(dot(V, H), 0.0));
    vec3 spec = F * (D_GGX(max(dot(N, H), 0.0), a) * energy * V_SmithGGXCorrelated(NdotV, NdotLs, a));
    vec3 diffuse = base * (1.0 - metal) / PI * (1.0 - F);
    // A reflection is never brighter than the light it reflects: bound the
    // highlight by the source radiance times the Fresnel reflectance.
    // The representative point may lie up to one sphere radius off the centre.
    // Once the centre is behind the surface, only the part of the sphere still
    // above its horizon can reflect: none when the whole sphere is below.
    float above = smoothstep(-sr, 0.0, dot(N, L));
    // `radiance` is the sphere's mean, which is what lights a rough surface.
    // A near-mirror (the rain film) shows the source itself, and the drawn
    // fireball's core is several times brighter than its mean (fireball.frag):
    // the bound follows the core as the lobe narrows.
    float core = mix(kCoreOverMean, 1.0, smoothstep(0.02, 0.25, a));
    vec3 highlight = min(radiance * solid * spec * NdotLs, radiance * F) * core * above;
    return radiance * solid * diffuse * NdotL + highlight;
}

// Plate normals are stored as (right, up, towards the viewer) in x, y; z is
// rebuilt. Camera space has y down and z away from the viewer.
vec3 plateNormalToCam(vec2 nxy)
{
    float nz = sqrt(max(1.0 - dot(nxy, nxy), 0.0));
    return vec3(nxy.x, -nxy.y, -nz);
}
