// Offline frame(t) renderer (CONTRACT 3.6): renders a QML scene into a float
// texture at an exact pixel size, without a window, and reads it back.
#pragma once
#include <QImage>
#include <QQmlEngine>
#include <QSize>
#include <QString>
#include <QVariantMap>
#include <vector>

struct FloatFrame {
    QSize size;
    std::vector<float> rgba;   // row-major, top row first, premultiplied
    bool valid() const { return !rgba.empty(); }
    double luminanceSum() const;
    float maxValue() const;
    QImage toImage8() const;                    // values are display-encoded
    bool writeExr(const QString &path) const;   // values are scene-linear
};

class OfflineRenderer {
public:
    enum Precision { Half, Float };
    OfflineRenderer(QQmlEngine *engine, const QUrl &qml, QSize size, Precision p, const QVariantMap &props);
    ~OfflineRenderer();
    bool ok() const { return m_ok; }
    void setProperty(const char *name, const QVariant &v);
    FloatFrame render();
private:
    struct Private;
    Private *d;
    bool m_ok = false;
};
