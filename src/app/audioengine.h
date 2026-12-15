// PipeWire playback of the launch mix (CONTRACT 8). The visual clock is the
// master: every audio buffer is positioned from CLOCK_MONOTONIC and the
// sink's reported delay, so the engine never blocks, stalls or steers the
// sequence. With no PipeWire daemon, no sink, or a sink that disappears
// mid-run, the launch simply continues without sound.
//
// The graph quantum is left alone: no latency or quantum property is set.
#pragma once
#include "audio.h"
#include <QString>
#include <atomic>

struct pw_stream;
struct pw_thread_loop;

class AudioEngine {
public:
    struct Options {
        QString target;            // sink node name; empty = the default sink
        bool dontReconnect = false; // do not move to another sink if the target goes away
    };
    // `click` may be null. The mix and the click stem must outlive the engine.
    AudioEngine(const ptm::Mix *mix, const ptm::Stem *click, const Options &options);
    ~AudioEngine();
    AudioEngine(const AudioEngine &) = delete;
    AudioEngine &operator=(const AudioEngine &) = delete;

    bool connected() const { return m_stream != nullptr; }
    void setActive(bool active);           // an inactive stream lets the sink suspend
    // Sink latency L_audio in milliseconds, as last reported by PipeWire;
    // negative until the first buffer has been requested.
    double latencyMs() const;
    // Length of one graph cycle in milliseconds (the host quantum; read, never set).
    double quantumMs() const { return double(m_quantumFrames.load()) * 1e3 / ptm::kSampleRate; }
    // The mix frame for t = 0 is heard at this CLOCK_MONOTONIC time (ns).
    void arm(qint64 heardAtNs);
    void disarm();
    void playClick();                      // Click 1: immediate, not latency-compensated

    struct Stats { qint64 callbacks, framesPlayed, resyncs, firstFrameErrorNs; QString state; };
    Stats stats() const;
    static qint64 nowNs();                 // CLOCK_MONOTONIC

    // Called by PipeWire.
    void process();
    void stateChanged(int state, const char *error);

private:
    const ptm::Mix *m_mix;
    const ptm::Stem *m_click;
    pw_thread_loop *m_loop = nullptr;
    pw_stream *m_stream = nullptr;
    std::atomic<bool> m_armed{false};
    std::atomic<qint64> m_t0{0};
    std::atomic<qint64> m_clickPos{-1};
    std::atomic<qint64> m_latencyNs{-1};
    std::atomic<qint64> m_quantumFrames{1024};
    std::atomic<qint64> m_callbacks{0}, m_framesPlayed{0}, m_resyncs{0}, m_firstError{0};
    std::atomic<int> m_state{0};
    qint64 m_pos = 0;                      // next mix frame; audio thread only
    bool m_synced = false;                 // audio thread only
};
