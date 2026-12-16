// The three layer-shell surface types of CONTRACT 7.1, created through
// LayerShellQt, plus the swap-chain report required by CONTRACT 1.2.
#pragma once
#include "sequence.h"
#include <QHash>
#include <QMutex>
#include <QObject>
#include <QQmlEngine>
#include <QQuickView>
#include <QScreen>
#include <atomic>

struct SurfaceOptions {
    QString heroOutput;        // from anchors.canvas.output unless overridden
    bool testPattern = false;
    bool alignMarks = false;          // Phase 8 mapping check
    QPointF alignOffset;              // the overlay's marks are drawn this far from the widget's
    bool devTrigger = false;   // a click on A05 starts the sequence (scaffold only)
    bool probe = false;        // print one report line for the widget and quit
    bool mapOnDemand = false;  // old behaviour: map the transient surfaces only when needed
    bool hdrRequested = true;
    bool sdrTransform = false; // keep the SDR tone map even on an HDR swap chain (calibration)
};

class Surfaces : public QObject {
    Q_OBJECT
public:
    Surfaces(QQmlEngine *engine, Sequence *seq, const SurfaceOptions &opt, QObject *parent = nullptr);
    ~Surfaces() override;
    bool create();             // false if the hero output is missing

    // Unit vector pointing from the edge of `side` that faces `hero` into `side`.
    static QPointF innerEdge(const QRect &hero, const QRect &side);

    // Frames presented by each surface: in total, and while it was dormant
    // after its warm-up. The second number must stay 0 (CONTRACT 5.1).
    struct FrameCount { QString role; qint64 total = 0; qint64 dormant = 0; double maxLiveGapMs = 0; int maxLiveGapTick = 0; };
    QList<FrameCount> frameCounts() const;
    void resetFrameCounts();

private:
    QQuickView *makeView(QScreen *screen, const QString &scope, bool overlayLayer, bool clickThrough,
                         const QUrl &qml, const QVariantMap &props);
    void report(QQuickView *view, const QString &role);
    void applyMapping();

    QQmlEngine *m_engine;
    Sequence *m_seq;
    SurfaceOptions m_opt;
    QScreen *m_hero = nullptr;
    QQuickView *m_widget = nullptr;
    QQuickView *m_overlay = nullptr;
    QList<QQuickView *> m_sides;
    QHash<QQuickView *, bool> m_reported;
    struct Count { QString role; bool live = true; qint64 total = 0, dormant = 0, lastNs = 0, maxGapNs = 0; int settle = 0, maxGapTick = 0; };
    QHash<QQuickView *, Count> m_counts;
    std::atomic<int> m_frameTick{0};
    mutable QMutex m_countLock;   // frameSwapped arrives on each window's render thread
    void setLive(QQuickView *view, bool live);
};
