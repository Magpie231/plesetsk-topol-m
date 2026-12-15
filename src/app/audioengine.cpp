#include "audioengine.h"
#include <QLoggingCategory>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <ctime>

#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wpedantic"
#pragma GCC diagnostic ignored "-Wmissing-field-initializers"
#pragma GCC diagnostic ignored "-Wold-style-cast"
#include <pipewire/pipewire.h>
#include <spa/param/audio/format-utils.h>
#pragma GCC diagnostic pop

Q_LOGGING_CATEGORY(lcAudio, "ptm.audio")

static constexpr int kStride = sizeof(float) * ptm::kChannels;
// A buffer that lands more than this far from where the clock says it should
// be is repositioned. Smaller errors are left alone: over a 21 s sequence
// crystal drift stays well inside it (CONTRACT 8).
static constexpr qint64 kResyncFrames = ptm::kSampleRate / 200;   // 5 ms

qint64 AudioEngine::nowNs()
{
    timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return qint64(ts.tv_sec) * 1000000000LL + ts.tv_nsec;
}

static void onProcess(void *data) { static_cast<AudioEngine *>(data)->process(); }
static void onState(void *data, pw_stream_state, pw_stream_state state, const char *error)
{
    static_cast<AudioEngine *>(data)->stateChanged(int(state), error);
}

static pw_stream_events makeEvents()
{
    pw_stream_events e{};
    e.version = PW_VERSION_STREAM_EVENTS;
    e.state_changed = onState;
    e.process = onProcess;
    return e;
}
static const pw_stream_events kEvents = makeEvents();

AudioEngine::AudioEngine(const ptm::Mix *mix, const ptm::Stem *click, const Options &options)
    : m_mix(mix), m_click(click)
{
    pw_init(nullptr, nullptr);
    m_loop = pw_thread_loop_new("ptm-audio", nullptr);
    if (!m_loop) {
        qCWarning(lcAudio) << "no PipeWire loop; running silent";
        return;
    }
    pw_properties *props = pw_properties_new(PW_KEY_MEDIA_TYPE, "Audio", PW_KEY_MEDIA_CATEGORY, "Playback",
                                             PW_KEY_MEDIA_ROLE, "Game", PW_KEY_NODE_NAME, "plesetsk-topol-m",
                                             PW_KEY_NODE_DESCRIPTION, "Plesetsk Topol-M", nullptr);
    if (!options.target.isEmpty())
        pw_properties_set(props, PW_KEY_TARGET_OBJECT, options.target.toUtf8().constData());
    if (options.dontReconnect)
        pw_properties_set(props, PW_KEY_NODE_DONT_RECONNECT, "true");
    // Connects to the daemon; null when there is none.
    m_stream = pw_stream_new_simple(pw_thread_loop_get_loop(m_loop), "plesetsk-topol-m", props, &kEvents, this);
    if (!m_stream) {
        qCWarning(lcAudio, "no PipeWire daemon (%s); the launch will run silent", std::strerror(errno));
        return;
    }
    spa_audio_info_raw info{};
    info.format = SPA_AUDIO_FORMAT_F32;
    info.rate = ptm::kSampleRate;
    info.channels = ptm::kChannels;
    info.position[0] = SPA_AUDIO_CHANNEL_FL;
    info.position[1] = SPA_AUDIO_CHANNEL_FR;
    uint8_t buffer[1024];
    spa_pod_builder b;
    spa_pod_builder_init(&b, buffer, sizeof(buffer));
    const spa_pod *params[1] = {spa_format_audio_raw_build(&b, SPA_PARAM_EnumFormat, &info)};
    const auto flags = pw_stream_flags(PW_STREAM_FLAG_AUTOCONNECT | PW_STREAM_FLAG_MAP_BUFFERS | PW_STREAM_FLAG_RT_PROCESS);
    if (pw_stream_connect(m_stream, PW_DIRECTION_OUTPUT, PW_ID_ANY, flags, params, 1) < 0
        || pw_thread_loop_start(m_loop) < 0) {
        qCWarning(lcAudio) << "cannot start the PipeWire stream; running silent";
        pw_stream_destroy(m_stream);
        m_stream = nullptr;
    }
}

AudioEngine::~AudioEngine()
{
    if (m_loop) pw_thread_loop_stop(m_loop);
    if (m_stream) pw_stream_destroy(m_stream);
    if (m_loop) pw_thread_loop_destroy(m_loop);
}

void AudioEngine::setActive(bool active)
{
    if (!m_stream) return;
    pw_thread_loop_lock(m_loop);
    pw_stream_set_active(m_stream, active);
    pw_thread_loop_unlock(m_loop);
}

double AudioEngine::latencyMs() const
{
    const qint64 ns = m_latencyNs.load(std::memory_order_relaxed);
    return ns < 0 ? -1.0 : double(ns) * 1e-6;
}

void AudioEngine::arm(qint64 heardAtNs)
{
    m_t0.store(heardAtNs);
    m_resyncs.store(-1);          // the first positioning is not a resync
    m_framesPlayed.store(0);
    m_armed.store(true);
}

void AudioEngine::disarm() { m_armed.store(false); }

void AudioEngine::playClick()
{
    if (m_click) m_clickPos.store(0);
}

AudioEngine::Stats AudioEngine::stats() const
{
    static const char *names[] = {"error", "unconnected", "connecting", "paused", "streaming"};
    const int s = m_state.load() + 1;
    return {m_callbacks.load(), m_framesPlayed.load(), std::max<qint64>(0, m_resyncs.load()), m_firstError.load(),
            QString::fromLatin1(s >= 0 && s < 5 ? names[s] : "?")};
}

void AudioEngine::stateChanged(int state, const char *error)
{
    m_state.store(state);
    if (state == PW_STREAM_STATE_ERROR)
        qCWarning(lcAudio, "stream error: %s; the launch continues silent", error ? error : "unknown");
    else
        qCInfo(lcAudio, "stream %s", pw_stream_state_as_string(pw_stream_state(state)));
    if (state != PW_STREAM_STATE_STREAMING) m_latencyNs.store(-1);
}

// Real-time thread: no locks, no allocation, no logging.
void AudioEngine::process()
{
    pw_buffer *buf = pw_stream_dequeue_buffer(m_stream);
    if (!buf) return;
    spa_data &d = buf->buffer->datas[0];
    auto *dst = static_cast<float *>(d.data);
    if (!dst) { pw_stream_queue_buffer(m_stream, buf); return; }
    qint64 n = d.maxsize / kStride;
    if (buf->requested) n = std::min<qint64>(n, qint64(buf->requested));
    std::memset(dst, 0, size_t(n) * kStride);
    m_quantumFrames.store(n, std::memory_order_relaxed);

    // When will the first frame of this buffer be heard?
    qint64 now = nowNs(), latency = 0;
    pw_time tm{};
    if (pw_stream_get_time_n(m_stream, &tm, sizeof(tm)) == 0 && tm.rate.denom) {
        const double perUnit = 1e9 * double(tm.rate.num) / double(tm.rate.denom);
        latency = qint64(double(std::max<int64_t>(0, tm.delay)) * perUnit)
                  + qint64(double(tm.queued + tm.buffered) * 1e9 / ptm::kSampleRate);
        if (tm.now) now = tm.now;
        m_latencyNs.store(latency, std::memory_order_relaxed);
    }

    if (m_armed.load(std::memory_order_relaxed)) {
        const qint64 t0 = m_t0.load(std::memory_order_relaxed);
        const qint64 want = m_mix->origin
            + qint64(std::llround(double(now + latency - t0) * ptm::kSampleRate * 1e-9));
        if (m_resyncs.load(std::memory_order_relaxed) < 0) {
            m_pos = want;
            m_resyncs.store(0, std::memory_order_relaxed);
        } else if (std::llabs(want - m_pos) > kResyncFrames) {
            m_pos = want;
            m_resyncs.fetch_add(1, std::memory_order_relaxed);
        }
        const qint64 total = m_mix->frames();
        const qint64 from = std::clamp<qint64>(m_pos, 0, total), to = std::clamp<qint64>(m_pos + n, 0, total);
        if (to > from) {
            std::memcpy(dst + (from - m_pos) * ptm::kChannels, m_mix->pcm.data() + from * ptm::kChannels,
                        size_t(to - from) * kStride);
            if (m_framesPlayed.load(std::memory_order_relaxed) == 0)
                m_firstError.store(qint64(double(want - m_pos) * 1e9 / ptm::kSampleRate), std::memory_order_relaxed);
            m_framesPlayed.fetch_add(to - from, std::memory_order_relaxed);
        }
        m_pos += n;
    }

    // Click 1 voice, mixed on top.
    qint64 click = m_clickPos.load(std::memory_order_relaxed);
    if (click >= 0 && m_click) {
        const qint64 left = std::min(n, m_click->frames - click);
        for (qint64 i = 0; i < left * ptm::kChannels; ++i)
            dst[i] += m_click->pcm[size_t(click * ptm::kChannels + i)];
        click += left;
        qint64 expected = click - left;
        m_clickPos.compare_exchange_strong(expected, click >= m_click->frames ? -1 : click);
    }

    d.chunk->offset = 0;
    d.chunk->stride = kStride;
    d.chunk->size = uint32_t(n * kStride);
    m_callbacks.fetch_add(1, std::memory_order_relaxed);
    pw_stream_queue_buffer(m_stream, buf);
}
