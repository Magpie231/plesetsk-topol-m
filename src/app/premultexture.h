// Texture loading without a second premultiply and without a drop to 8 bits
// (CONTRACT 4.1, gate G.5). Assets are stored premultiplied. Qt's own image
// path treats a PNG as straight alpha, premultiplies it again, and uploads
// 8-bit RGBA. RawTexture relabels the pixels as premultiplied, widens 16-bit
// data to 32-bit float (exact), and uploads the values unchanged.
//
//   RawTexture { source: "/abs/path.png" }      premultiplied RGBA asset
//   RawTexture { source: "builtin:noise" }      256x256 dither noise
//   RawTexture { source: "asset:pad.albedo" }   a packed texture from ptm::Assets
#pragma once
#include "assets.h"
#include "noise.h"
#include <QImage>
#include <QQuickItem>

class RawTextureProvider;

class RawTexture : public QQuickItem {
    Q_OBJECT
    Q_PROPERTY(QString source READ source WRITE setSource NOTIFY sourceChanged)
    Q_PROPERTY(bool nearest MEMBER m_nearest NOTIFY sourceChanged)
    Q_PROPERTY(bool repeat MEMBER m_repeat NOTIFY sourceChanged)
public:
    explicit RawTexture(QQuickItem *parent = nullptr);
    ~RawTexture() override;
    QString source() const { return m_source; }
    void setSource(const QString &s);
    bool isTextureProvider() const override { return true; }
    QSGTextureProvider *textureProvider() const override;

    static void setNoise(const ptm::DitherNoise &noise);
    static void setAssets(const ptm::Assets *assets);   // must outlive every RawTexture
    // Premultiplied pixels, either RGBA32FPx4 (16-bit sources) or RGBA8888.
    static QImage loadPremultiplied(const QString &path);
    static QImage widen(const QImage &rgba64);
signals:
    void sourceChanged();
private slots:
    void invalidate();
private:
    QString m_source;
    QImage m_image;
    bool m_nearest = false, m_repeat = false;
    mutable RawTextureProvider *m_provider = nullptr;
};
