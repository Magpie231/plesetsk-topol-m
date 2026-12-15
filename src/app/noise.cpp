#include "noise.h"
#include <QFileInfo>
#include <algorithm>
#include <cmath>
#include <numeric>
#include <vector>

namespace ptm {
namespace {
const int N = 256;

quint32 pcg(quint32 &state)
{
    state = state * 747796405u + 2891336453u;
    quint32 w = ((state >> ((state >> 28u) + 4u)) ^ state) * 277803737u;
    return (w >> 22u) ^ w;
}

// Toroidal separable Gaussian blur.
void blur(std::vector<float> &v, float sigma)
{
    const int r = int(std::ceil(sigma * 3));
    std::vector<float> k(2 * r + 1);
    float sum = 0;
    for (int i = -r; i <= r; ++i) sum += k[i + r] = std::exp(-0.5f * i * i / (sigma * sigma));
    for (float &x : k) x /= sum;
    std::vector<float> t(v.size());
    for (int y = 0; y < N; ++y)
        for (int x = 0; x < N; ++x) {
            float a = 0;
            for (int i = -r; i <= r; ++i) a += k[i + r] * v[y * N + ((x + i) & (N - 1))];
            t[y * N + x] = a;
        }
    for (int y = 0; y < N; ++y)
        for (int x = 0; x < N; ++x) {
            float a = 0;
            for (int i = -r; i <= r; ++i) a += k[i + r] * t[((y + i) & (N - 1)) * N + x];
            v[y * N + x] = a;
        }
}
} // namespace

QImage placeholderNoise(quint32 seed)
{
    QImage img(N, N, QImage::Format_RGBA64);
    for (int c = 0; c < 4; ++c) {
        quint32 s = seed + 0x9E3779B9u * quint32(c + 1);
        std::vector<float> v(N * N);
        for (float &x : v) x = float(pcg(s)) / 4294967296.0f;
        // Two rounds of high-pass followed by a rank transform push the energy
        // out of the low frequencies while keeping a uniform histogram.
        for (int round = 0; round < 2; ++round) {
            std::vector<float> low = v;
            blur(low, 1.5f);
            for (int i = 0; i < N * N; ++i) v[i] -= low[i];
            std::vector<int> order(N * N);
            std::iota(order.begin(), order.end(), 0);
            std::stable_sort(order.begin(), order.end(), [&](int a, int b) { return v[a] < v[b]; });
            for (int i = 0; i < N * N; ++i) v[order[i]] = (i + 0.5f) / float(N * N);
        }
        for (int y = 0; y < N; ++y) {
            auto *line = reinterpret_cast<quint16 *>(img.scanLine(y));
            for (int x = 0; x < N; ++x) line[x * 4 + c] = quint16(v[y * N + x] * 65535.0f + 0.5f);
        }
    }
    return img;
}

DitherNoise loadDitherNoise(const QString &repoRoot)
{
    return loadDitherNoiseFile(repoRoot + "/assets/processed/bluenoise_256.png");
}

DitherNoise loadDitherNoiseFile(const QString &path)
{
    if (QFileInfo::exists(path)) {
        QImage img(path);
        if (img.width() == N && img.height() == N)
            return {img.convertToFormat(QImage::Format_RGBA64), false, path};
    }
    return {placeholderNoise(0x50555348u), true, QStringLiteral("built-in placeholder")};
}

} // namespace ptm
