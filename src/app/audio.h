// Audio stems, the cue-aligned launch mix and the micro-impulse (CONTRACT 8).
// Plain data and arithmetic: no audio device and no decoder library. The
// stems are uncompressed WAV files read directly; PipeWire playback lives in
// audioengine.*.
#pragma once
#include "cues.h"
#include <QList>
#include <QPointF>
#include <QString>
#include <vector>

namespace ptm {

inline constexpr int kSampleRate = 48000;
inline constexpr int kChannels = 2;

struct Stem {
    QString id;                 // "a02"
    QString name;               // "a02_detent_thud"
    qint64 frames = 0;
    qint64 transientFrame = -1; // MANIFEST transient_sample; -1 if the stem has no marked onset
    std::vector<float> pcm;     // interleaved stereo, 48 kHz, full scale = 1.0
};

class AudioBank {
public:
    // Reads assets/audio/MANIFEST.json and every stem it lists. Throws
    // std::runtime_error on a missing file, a format other than 48 kHz stereo
    // PCM/float WAV, or a length that disagrees with the manifest.
    static AudioBank load(const QString &repoRoot);
    const QList<Stem> &stems() const { return m_stems; }
    const Stem *byName(const QString &name) const;

private:
    QList<Stem> m_stems;
};

// One stem laid on the timeline. Frames are counted from t = 0 (C00) at
// 48 kHz, 400 frames per 120 Hz tick.
struct Placement {
    QString cue;
    const Stem *stem = nullptr;
    qint64 start = 0;           // timeline frame of the stem's first frame
    qint64 length = 0;          // frames played
    double gain = 1.0;          // linear
    qint64 edgeFade = 0;        // sine-squared fade at both ends, in frames
    bool cueGain = false;       // multiply by the cue's `gain` envelope
};

// The stem's marked onset lands on the cue tick. A cue with a `gain`
// envelope is shaped by it and ends with the cue. C16 replays the hydraulics
// for its own duration at -2 dB with smooth edges (Phase 2 trial mix).
QList<Placement> planMix(const Timeline &t, const AudioBank &bank);

struct Mix {
    qint64 origin = 0;          // index of the frame that belongs to t = 0
    std::vector<float> pcm;     // interleaved stereo
    qint64 frames() const { return qint64(pcm.size()) / kChannels; }
    double peakDbfs() const;
};
Mix renderMix(const Timeline &t, const QList<Placement> &plan);

// Micro-impulse (CONTRACT 8): a content-only displacement lasting 150 ms after
// the mortar thump (C06) and after the sub-bass hit (C10). It follows each
// stem's own loudness envelope and is a pure function of the tick.
class Impulse {
public:
    static constexpr double kCapPx = 4.0;       // at 3840x2160; never exceeded
    static constexpr int kTicks = 18;           // 150 ms at 120 Hz
    static Impulse build(const Timeline &t, const AudioBank &bank);
    QPointF at(int tick) const;                 // pixels at 4K; (0,0) outside the two windows
    struct Window { int startTick; QList<QPointF> offsets; };
    const QList<Window> &windows() const { return m_windows; }

private:
    QList<Window> m_windows;
};

} // namespace ptm
