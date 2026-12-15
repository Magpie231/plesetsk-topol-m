// The three layer-shell surface types of CONTRACT 7.1, created through
// LayerShellQt, plus the swap-chain report required by CONTRACT 1.2.
#pragma once
#include "sequence.h"
#include <QHash>
#include <QObject>
#include <QQmlEngine>
#include <QQuickView>
#include <QScreen>

struct SurfaceOptions {
    QString heroOutput;        // from anchors.canvas.output unless overridden
    bool testPattern = false;
    bool devTrigger = false;   // a click on A05 starts the sequence (scaffold only)
    bool probe = false;        // print one report line for the widget and quit
    bool hdrRequested = true;
    bool sdrTransform = false; // keep the SDR tone map even on an HDR swap chain (calibration)
};

class Surfaces : public QObject {
    Q_OBJECT
public:
    Surfaces(QQmlEngine *engine, Sequence *seq, const SurfaceOptions &opt, QObject *parent = nullptr);
    bool create();             // false if the hero output is missing

    // Unit vector pointing from the edge of `side` that faces `hero` into `side`.
    static QPointF innerEdge(const QRect &hero, const QRect &side);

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
};
