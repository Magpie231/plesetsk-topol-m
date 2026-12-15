// Loader for assets/processed (CONTRACT 2.1, 4.1, 9.2; scripts/phase04.md).
//
// Decode discipline, applied once here and nowhere else:
//   - every file must be declared `transfer: linear`; nothing is sRGB-decoded
//     at run time, so a file declared otherwise is refused;
//   - `_albedo` is premultiplied RGBA16 and is passed on bit-exact as
//     RGBA32F (16-bit values are exact in a 32-bit float), never multiplied
//     by alpha again;
//   - `_height` becomes metres: metres_min + R * (metres_max - metres_min);
//   - `_normal` is 2 * RGB - 1 (right, up, towards the viewer);
//   - `_matid` keeps its integer index and is only ever sampled nearest;
//   - `thermal_lut` stays normalised; shaders multiply by `peak_linear`.
//
// Each plate's maps are packed into three textures so that a shader needs
// few samplers:
//   <plate>.albedo  RGBA32F  premultiplied linear colour
//   <plate>.nra     RGBA16F  normal x, normal y, roughness, ambient occlusion
//   <plate>.hmm     RGBA16F  height (m), metalness, material id, emissive or shadow-catcher
// Isolated plates are cropped to their content, and the toggle and sabot
// plates are reduced to their on-stage size with an area filter in linear
// light.
#pragma once
#include <QHash>
#include <QImage>
#include <QJsonObject>
#include <QRect>
#include <QSize>
#include <QString>
#include <QStringList>
#include <QVector3D>

namespace ptm {

struct PlateInfo {
    QString source;        // manifest plate, e.g. "P03_lid_closed"
    QSize canvas;          // the plate's own canvas
    QRect box;             // the part the textures cover, in plate pixels
    double scale = 1;      // texels per plate pixel
    bool fourth_is_emissive = false;
};

class Assets {
public:
    struct Options {
        QString dir;                 // directory holding MANIFEST.json
        bool verifyHashes = false;   // check every loaded file against its sha256
        bool withDormant = false;    // also load P01 (idle-match check only)
        QSizeF triggerFit;           // P08's content is reduced to fit this size; P09..P11 use the same factor
        double sabotScale = 1;
    };
    // Never throws: problems are returned as text and ok() is false.
    static Assets load(const Options &opt);

    bool ok() const { return m_ok; }
    QStringList problems() const { return m_problems; }
    QString dir() const { return m_dir; }
    int fileCount() const { return m_files; }
    double loadSeconds() const { return m_seconds; }
    qint64 textureBytes() const;

    bool has(const QString &key) const { return m_images.contains(key); }
    QImage image(const QString &key) const { return m_images.value(key); }
    QStringList keys() const { return m_images.keys(); }
    PlateInfo plate(const QString &name) const { return m_plates.value(name); }
    QJsonObject entry(const QString &id) const { return m_entries.value(id); }

    // Thermal LUT (CONTRACT 3.2). u in [0, 1]: 0 hot, 1 cold. Linear radiance.
    QVector3D lut(double u) const;
    double lutPeak() const { return m_lutPeak; }
    double kelvinToU(double kelvin) const;
    int flipbookCells() const { return m_cells; }
    QSize flipbookGrid() const { return m_grid; }     // columns x rows

    // Logical plate names.
    static QStringList spriteNames();
    static QString sourceOf(const QString &name);

private:
    bool m_ok = false;
    QStringList m_problems;
    QString m_dir;
    int m_files = 0;
    double m_seconds = 0;
    QHash<QString, QImage> m_images;
    QHash<QString, PlateInfo> m_plates;
    QHash<QString, QJsonObject> m_entries;
    QList<QVector3D> m_lut;
    QList<QPair<double, double>> m_kelvinToU;
    double m_lutPeak = 1;
    int m_cells = 24;
    QSize m_grid{6, 4};
};

} // namespace ptm
