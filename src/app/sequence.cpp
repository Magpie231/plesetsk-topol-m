#include "sequence.h"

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

bool Sequence::sideWanted() const
{
    return m_running && m_tick >= m_t.cue("C09").tick && m_tick < m_t.cue("C12").tick;
}

void Sequence::start()
{
    if (m_running) return;        // clicks during a running sequence are ignored
    m_running = true;
    m_tick = 0;
    m_clock.start();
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
    const int now = ptm::tickAt(m_clock.nsecsElapsed() * 1e-9, m_t.tickHz());
    const bool wasOverlay = m_overlay, wasSide = m_side;
    if (now >= m_t.endTick()) {
        m_tick = 0;
        m_running = false;
        m_timer.stop();
        emit runningChanged();
    } else if (now != m_tick) {
        m_tick = now;
    }
    emit tickChanged();
    m_overlay = overlayWanted();
    m_side = sideWanted();
    if (m_overlay != wasOverlay || m_side != wasSide) emit mappingChanged();
}
