// Phase 1 camera (CONTRACT 5.3). Camera space: x right, y down, z forward.
// `cam` = (focal px, principal x px, principal y px, camera height m),
// `pitch` = (cos, sin) of the upward pitch.
vec3 camRay(vec2 px, vec4 cam) { return vec3((px - cam.yz) / cam.x, 1.0); }

// World height (m above the apron) of the camera-space point p.
float worldHeight(vec3 p, vec4 cam, vec2 pitch) { return cam.w - pitch.x * p.y + pitch.y * p.z; }

// Camera-space point seen at `px` whose world height is `h`. Rays that never
// reach that height (at or above the horizon for ground points) land far away.
vec3 pointAtHeight(vec2 px, float h, vec4 cam, vec2 pitch)
{
    vec3 r = camRay(px, cam);
    float dy = -pitch.x * r.y + pitch.y * r.z;      // world Y per unit of ray
    float t = (h - cam.w) / (abs(dy) > 1e-5 ? dy : -1e-5);
    return r * clamp(t, 0.05, 400.0);
}

vec2 projectCam(vec3 p, vec4 cam) { return cam.yz + cam.x * p.xy / p.z; }

// World "up" expressed in camera space.
vec3 upInCam(vec2 pitch) { return vec3(0.0, -pitch.x, pitch.y); }
