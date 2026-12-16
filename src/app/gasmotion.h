// Local deformation of one smoke slice, in normalised texture coordinates.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <vector>
#if defined(__SSE2__) && (defined(__GNUC__) || defined(__clang__))
#include <xmmintrin.h>
#endif

namespace ptm::gas {

using Channels = std::array<float, 4>;   // drift, lift, roll, expansion
struct State { Channels x{}, v{}; };
constexpr int rate = 60;
constexpr float dt = 1.f / rate;
constexpr float drag = 1.f / (1.f + 2.4f * dt);

inline void scalarStep(State &s, const Channels &force)
{
    for (int j = 0; j < 4; ++j) {
        s.v[j] = (s.v[j] + dt * force[j]) * drag;
        s.x[j] += dt * s.v[j];
    }
}

inline void step(State &s, const Channels &force)
{
#if defined(__SSE2__) && (defined(__GNUC__) || defined(__clang__))
    // Semi-implicit Euler with implicit linear drag, all four lanes at once.
    // Early clobbers keep the time step live through both updates.
    __m128 x = _mm_loadu_ps(s.x.data()), v = _mm_loadu_ps(s.v.data());
    __m128 a = _mm_loadu_ps(force.data());
    __asm__("mulps %[dt], %[a]\n\t"
            "addps %[a], %[v]\n\t"
            "mulps %[drag], %[v]\n\t"
            "movaps %[v], %[a]\n\t"
            "mulps %[dt], %[a]\n\t"
            "addps %[a], %[x]"
            : [x] "+x"(x), [v] "+&x"(v), [a] "+&x"(a)
            : [dt] "x"(_mm_set1_ps(dt)), [drag] "x"(_mm_set1_ps(drag)));
    _mm_storeu_ps(s.x.data(), x);
    _mm_storeu_ps(s.v.data(), v);
#else
    scalarStep(s, force);
#endif
}

// Bake at scene construction. Rendering, seeking and skipped frames all sample
// the same trajectory, including at fractional shutter times.
class Motion {
public:
    Motion(float seed, bool low, double seconds)
    {
        const int n = std::max(1, int(std::ceil(seconds * rate)));
        m_samples.resize(n + 1);
        State s;
        const float phase = seed * 6.2831853f;
        for (int i = 0; i < n; ++i) {
            const float t = i * dt, warmth = std::exp(-1.5f * t);
            const float gust = std::sin(phase + 2.6f * t);
            step(s, {0.13f * gust - 6.f * s.x[0],
                     (low ? 0.14f : 0.34f) * warmth - 1.1f * s.x[1],
                     4.8f * warmth + 2.1f * gust - 3.6f * s.x[2],
                     0.67f * warmth - 1.6f * s.x[3]});
            m_samples[i + 1] = s.x;
        }
    }

    Channels at(double seconds) const
    {
        const double f = std::clamp(seconds * rate, 0.0, double(m_samples.size() - 1));
        const auto i = std::min(std::size_t(f), m_samples.size() - 2);
        Channels result;
        for (int j = 0; j < 4; ++j)
            result[j] = std::lerp(m_samples[i][j], m_samples[i + 1][j], float(f - i));
        return result;
    }
private:
    std::vector<Channels> m_samples;
};

} // namespace ptm::gas
