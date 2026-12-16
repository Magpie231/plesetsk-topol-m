#include <QThread>
#include "sequence.h"
#include <algorithm>
#include <ctime>

qint64 Sequence::nowNs()
{
    timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return qint64(ts.tv_sec) * 1000000000LL + ts.tv_nsec;
}

Sequence::Sequence(const ptm::Timeline &timeline, QObject *parent)
    : QObject(parent), m_t(timeline)
{
    m_timer.setTimerType(Qt::PreciseTimer);
    m_timer.setInterval(2);
    connect(&m_timer, &QTimer::timeout, this, &Sequence::poll);
}

double Sequence::kelvin() const
{
    double k = 0;
    for (const ptm::Cue &q : m_t.cues()) {
        const auto it = q.scalars.constFind("emitter_kelvin");
        if (it == q.scalars.constEnd()) continue;
        if (k == 0 || q.tick <= m_tick) k = *it;
    }
    return k;
}

bool Sequence::overlayWanted() const { return m_running && m_tick < m_t.endTick(); }

double Sequence::sideLight() const
{
    const double remaining = std::clamp((m_t.cue("C12").tick - m_tick) / 24.0, 0.0, 1.0);
    return light() * remaining * remaining * (3.0 - 2.0 * remaining);
}

bool Sequence::sideWanted() const
{
    return m_running && m_tick >= m_t.cue("C09").tick && m_tick < m_t.cue("C12").tick;
}

void Sequence::start()
{
    if (m_running) return;        // clicks during a running sequence are ignored
    const qint64 click = nowNs();
    m_t0 = m_commit ? m_commit(click) : click;
    m_running = true;
    m_tick = 0;
    m_lastPoll = click;
    m_maxGapNs = 0;
    m_stalls.clear();
    m_timer.start();
    emit runningChanged();
    emit tickChanged();
    poll();
}

void Sequence::setTick(int tick)
{
    m_tick = qBound(0, tick, m_t.endTick());
    emit tickChanged();
}

void Sequence::poll()
{
    const qint64 clock = nowNs();
    if (clock - m_lastPoll > m_maxGapNs) { m_maxGapNs = clock - m_lastPoll; m_maxGapTick = m_tick; }
    if (clock - m_lastPoll > 1000000000LL / m_t.tickHz() && m_stalls.size() < 64)
        m_stalls.append({m_tick, double(clock - m_lastPoll) * 1e-6});
    m_lastPoll = clock;
    // Until t = 0 (latency compensation) the sequence waits at tick 0.
    const int now = clock < m_t0 ? 0 : ptm::tickAt(double(clock - m_t0) * 1e-9, m_t.tickHz());
    const bool wasOverlay = m_overlay, wasSide = m_side;
    if (now >= m_t.endTick()) {
        m_lastRunNs = clock - m_t0;
        m_tick = 0;
        m_running = false;
        m_timer.stop();
        emit runningChanged();
    } else if (now != m_tick) {
        m_tick = now;
    }
    emit tickChanged();
    if (m_stallFrom >= 0) {
        // The poll after an injected stall: the state must be the one the clock asks for.
        const int want = ptm::tickAt(double(clock - m_t0) * 1e-9, m_t.tickHz());
        qInfo("injected stall: %d ms at tick %d; next poll %.2f ms after the stall ended is at tick %d, the clock asks for tick %d: %s",
              m_stallMs, m_stallFrom, double(clock - m_stallEndNs) * 1e-6, m_tick, want, m_tick == want ? "PASS" : "FAIL");
        m_stallFrom = -1;
    } else if (m_running && m_stallTick >= 0 && m_tick >= m_stallTick) {
        m_stallFrom = m_tick;
        m_stallTick = -1;
        QThread::msleep(m_stallMs);
        m_stallEndNs = nowNs();
    }
    m_overlay = overlayWanted();
    m_side = sideWanted();
    if (m_overlay != wasOverlay || m_side != wasSide) emit mappingChanged();
}
