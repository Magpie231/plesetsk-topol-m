// Dither noise. The gate texture is assets/processed/bluenoise_256.png, baked
// by scripts/bake_bluenoise.py (CONTRACT 1.3). Until that asset exists the
// scaffold uses a deterministic high-passed stand-in, and says so in the log.
#pragma once
#include <QImage>
#include <QString>

namespace ptm {
struct DitherNoise {
    QImage image;      // 256x256 RGBA64, four independent uniform channels
    bool placeholder;  // true when the baked asset was not found
    QString source;
};
DitherNoise loadDitherNoise(const QString &repoRoot);
DitherNoise loadDitherNoiseFile(const QString &path);   // falls back to the placeholder
QImage placeholderNoise(quint32 seed);
} // namespace ptm
