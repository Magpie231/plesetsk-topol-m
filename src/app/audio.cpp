#include "audio.h"
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QtEndian>
#include <algorithm>
#include <cmath>
#include <numbers>
#include <stdexcept>

namespace ptm {

[[noreturn]] static void fail(const QString &what)
{
    throw std::runtime_error(what.toStdString());
}

// Minimal RIFF/WAVE reader: integer PCM (16, 24, 32 bit) and 32-bit float,
// plain or WAVE_FORMAT_EXTENSIBLE.
static std::vector<float> readWav(const QString &path, qint64 *frames)
{
    QFile f(path);
    if (!f.open(QIODevice::ReadOnly)) fail("cannot read " + path);
    const QByteArray d = f.readAll();
    auto u16 = [&](qsizetype o) { return qFromLittleEndian<quint16>(d.constData() + o); };
    auto u32 = [&](qsizetype o) { return qFromLittleEndian<quint32>(d.constData() + o); };
    if (d.size() < 12 || d.left(4) != "RIFF" || d.mid(8, 4) != "WAVE") fail(path + ": not a RIFF/WAVE file");
    int tag = 0, channels = 0, rate = 0, bits = 0;
    qsizetype dataAt = -1, dataLen = 0;
    for (qsizetype o = 12; o + 8 <= d.size();) {
        const QByteArray id = d.mid(o, 4);
        const qsizetype len = u32(o + 4);
        if (o + 8 + len > d.size()) fail(path + ": truncated chunk");
        if (id == "fmt ") {
            if (len < 16) fail(path + ": short fmt chunk");
            tag = u16(o + 8); channels = u16(o + 10); rate = int(u32(o + 12)); bits = u16(o + 22);
            if (tag == 0xFFFE && len >= 26) tag = u16(o + 8 + 24);   // sub-format
        } else if (id == "data") {
            dataAt = o + 8; dataLen = len;
        }
        o += 8 + len + (len & 1);
    }
    if (dataAt < 0 || !channels) fail(path + ": missing fmt or data chunk");
    if (rate != kSampleRate || channels != kChannels)
        fail(QString("%1: %2 Hz, %3 channels; stems must be 48000 Hz stereo").arg(path).arg(rate).arg(channels));
    const bool isFloat = tag == 3 && bits == 32;
    const bool isInt = tag == 1 && (bits == 16 || bits == 24 || bits == 32);
    if (!isFloat && !isInt) fail(QString("%1: unsupported sample format (tag %2, %3 bit)").arg(path).arg(tag).arg(bits));
    const int bytes = bits / 8;
    const qint64 n = dataLen / bytes;
    std::vector<float> out(static_cast<size_t>(n));
    const auto *p = reinterpret_cast<const uchar *>(d.constData() + dataAt);
    for (qint64 i = 0; i < n; ++i, p += bytes) {
        if (isFloat) {
            out[size_t(i)] = qFromLittleEndian<float>(p);
        } else if (bits == 16) {
            out[size_t(i)] = float(qFromLittleEndian<qint16>(p) / 32768.0);
        } else if (bits == 24) {
            const qint32 v = qint32(p[0] | (p[1] << 8) | (p[2] << 16)) << 8 >> 8;   // sign-extend
            out[size_t(i)] = float(v / 8388608.0);
        } else {
            out[size_t(i)] = float(qFromLittleEndian<qint32>(p) / 2147483648.0);
        }
    }
    *frames = n / channels;
    return out;
}

AudioBank AudioBank::load(const QString &repoRoot)
{
    const QString dir = repoRoot + "/assets/audio/";
    QFile mf(dir + "MANIFEST.json");
    if (!mf.open(QIODevice::ReadOnly)) fail("cannot read " + mf.fileName());
    QJsonParseError err;
    const QJsonObject root = QJsonDocument::fromJson(mf.readAll(), &err).object();
    if (err.error != QJsonParseError::NoError) fail(mf.fileName() + ": " + err.errorString());
    AudioBank bank;
    for (const QJsonValue &v : root.value("assets").toArray()) {
        const QJsonObject e = v.toObject();
        Stem s;
        s.id = e.value("id").toString();
        const QString file = e.value("file").toString();
        s.name = file.endsWith(".wav") ? file.chopped(4) : file;
        if (e.contains("transient_sample")) s.transientFrame = qint64(e.value("transient_sample").toDouble());
        s.pcm = readWav(dir + file, &s.frames);
        const qint64 want = qint64(e.value("num_samples").toDouble());
        if (want && want != s.frames)
            fail(QString("%1: %2 frames, the manifest says %3").arg(file).arg(s.frames).arg(want));
        if (s.transientFrame >= s.frames) fail(file + ": transient_sample is past the end");
        bank.m_stems << s;
    }
    if (bank.m_stems.isEmpty()) fail(mf.fileName() + ": no stems listed");
    return bank;
}

const Stem *AudioBank::byName(const QString &name) const
{
    for (const Stem &s : m_stems)
        if (s.name == name || s.id == name) return &s;
    return nullptr;
}

static constexpr qint64 kFramesPerTick = kSampleRate / 120;

QList<Placement> planMix(const Timeline &t, const AudioBank &bank)
{
    QList<Placement> plan;
    for (const Cue &q : t.cues()) {
        if (q.audio.isEmpty()) continue;
        Placement p;
        p.cue = q.id;
        p.stem = bank.byName(q.audio);
        if (!p.stem) fail(q.id + ": stem " + q.audio + " is not in assets/audio/MANIFEST.json");
        p.start = q.tick * kFramesPerTick - std::max<qint64>(0, p.stem->transientFrame);
        p.length = p.stem->frames;
        if (q.envelopes.contains("gain")) {
            // Shaped by the cue's own envelope, which ends at dur_ticks.
            p.cueGain = true;
            p.length = std::min(p.length, q.durTicks * kFramesPerTick);
        } else if (q.scalars.contains("audio_gain_db") || q.scalars.contains("audio_fade_ms")) {
            // A gated replay (C16: the lid closes to the same hydraulics):
            // level and edge fade come from the cue's own params
            // (CONTRACT 8, v1.9 D-4), and it lasts only as long as the cue.
            p.gain = std::pow(10.0, q.scalars.value("audio_gain_db", 0.0) / 20.0);
            p.length = std::min(p.length, q.durTicks * kFramesPerTick);
            p.edgeFade = qint64(std::llround(q.scalars.value("audio_fade_ms", 0.0) * kSampleRate / 1000.0));
        }
        plan << p;
    }
    return plan;
}

Mix renderMix(const Timeline &t, const QList<Placement> &plan)
{
    qint64 first = 0, last = t.endTick() * kFramesPerTick;
    for (const Placement &p : plan) {
        first = std::min(first, p.start);
        last = std::max(last, p.start + p.length);
    }
    Mix m;
    m.origin = -first;
    m.pcm.assign(size_t((last - first) * kChannels), 0.0f);
    for (const Placement &p : plan) {
        for (qint64 i = 0; i < p.length; ++i) {
            double g = p.gain;
            if (p.cueGain)
                g *= t.valueAt("gain", double(p.start + i) / kFramesPerTick);
            if (p.edgeFade > 0) {
                const qint64 edge = std::min(i, p.length - 1 - i);
                if (edge < p.edgeFade) {
                    const double s = std::sin(0.5 * std::numbers::pi * double(edge) / double(p.edgeFade));
                    g *= s * s;
                }
            }
            const size_t o = size_t((p.start + i + m.origin) * kChannels);
            m.pcm[o] += float(g * p.stem->pcm[size_t(i * kChannels)]);
            m.pcm[o + 1] += float(g * p.stem->pcm[size_t(i * kChannels + 1)]);
        }
    }
    return m;
}

double Mix::peakDbfs() const
{
    float peak = 0;
    for (float v : pcm) peak = std::max(peak, std::fabs(v));
    return peak > 0 ? 20.0 * std::log10(double(peak)) : -200.0;
}

// --- Micro-impulse ---------------------------------------------------------

// Loudness of the stem in each tick after its marked onset, 0..1.
static QList<double> onsetEnvelope(const Stem &s, int ticks)
{
    QList<double> e;
    double top = 0;
    const qint64 from = std::max<qint64>(0, s.transientFrame);
    for (int k = 0; k < ticks; ++k) {
        double sum = 0;
        qint64 n = 0;
        for (qint64 i = from + k * kFramesPerTick; i < from + (k + 1) * kFramesPerTick && i < s.frames; ++i, ++n) {
            const double l = s.pcm[size_t(i * 2)], r = s.pcm[size_t(i * 2 + 1)];
            sum += 0.5 * (l * l + r * r);
        }
        e << (n ? std::sqrt(sum / double(n)) : 0.0);
        top = std::max(top, e.last());
    }
    if (top > 0)
        for (double &v : e) v /= top;
    return e;
}

Impulse Impulse::build(const Timeline &t, const AudioBank &bank)
{
    // Stem, cue, peak amplitude in pixels at 4K. Starting values; the final
    // amplitudes are locked in Phase 9 and may only go down from the cap.
    struct Source { const char *stem; const char *cue; double px; };
    static constexpr Source sources[] = {{"a04_mortar_thump", "C06", 3.0}, {"a06_sub_bass", "C10", 4.0}};
    const double kHz = 20.0;                       // three cycles inside the 150 ms window
    Impulse imp;
    for (const Source &src : sources) {
        const Stem *s = bank.byName(src.stem);
        if (!s) fail(QString("micro-impulse: stem %1 is missing").arg(src.stem));
        const QList<double> env = onsetEnvelope(*s, kTicks);
        Window w;
        w.startTick = t.cue(src.cue).tick;
        // A fixed phase per window from the canonical seed, so it is the same on every run.
        quint32 h = t.seed("micro") ^ (quint32(w.startTick) * 2654435761u);
        h ^= h >> 15; h *= 2246822519u; h ^= h >> 13;
        const double phase = 2.0 * std::numbers::pi * double(h) / 4294967296.0;
        for (int k = 0; k < kTicks; ++k) {
            const double time = double(k) / t.tickHz();
            const double window = std::pow(std::cos(0.5 * std::numbers::pi * double(k) / kTicks), 2.0);
            const double a = src.px * env[k] * window;
            QPointF o(0.3 * a * std::sin(2.0 * std::numbers::pi * kHz * 1.5 * time + phase),
                      a * std::cos(2.0 * std::numbers::pi * kHz * time));
            const double len = std::hypot(o.x(), o.y());
            if (len > kCapPx) o *= kCapPx / len;   // hard cap, whatever the inputs
            w.offsets << o;
        }
        imp.m_windows << w;
    }
    return imp;
}

QPointF Impulse::at(int tick) const
{
    for (const Window &w : m_windows) {
        const int k = tick - w.startTick;
        if (k >= 0 && k < w.offsets.size()) return w.offsets[k];
    }
    return {};
}

} // namespace ptm
