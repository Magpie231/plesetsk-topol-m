"""Linear-light plate extraction, edge treatment and high-DPI type."""

from pathlib import Path

import cv2
import numpy as np
from baker_io import require, sha
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

S = np.arange(65536, dtype=np.float64) / 65535
SRGB = np.where(S <= 0.04045, S / 12.92, ((S + 0.055) / 1.055) ** 2.4).astype(np.float32)


def unmatte(black, coverage, white=None):
    """Six camera samples on opaque objects. Difference matting also retains transmission."""
    observed = SRGB[black]
    if white is None:
        alpha = np.where(black.any(axis=2), coverage, 0)
        require(np.array_equal(coverage > 0, alpha > 0), "AOV/black matte coverage mismatch")
    else:
        require(white.shape == black.shape and np.all(white >= black), "invalid companion")
        delta = SRGB[white] - observed
        require(np.ptp(delta, axis=2).max() < 0.001, "non-neutral background difference")
        alpha = np.clip(1 - delta.mean(axis=2), 0, 1)
        # Quantisation of the encoded white plate introduces sub-code noise.
        alpha[alpha > 1 - 1 / 65535] = 1
    require(np.all(observed.max(2) <= alpha + 0.001), "inconsistent matte")
    straight = np.clip(observed / np.maximum(alpha[..., None], 1.0e-6), 0, 1)
    return straight, alpha


def push_pull(colour, alpha):
    weight = np.where(alpha > 1 / 65535, alpha, 0).astype(np.float32)
    if weight.min() > 0:
        return colour
    require(weight.max() > 0, "empty foreground")
    layers = []
    while weight.min() == 0:
        layers.append((colour, weight))
        h, w = weight.shape
        size = ((w + 1) // 2, (h + 1) // 2)
        colour = cv2.resize(colour * weight[..., None], size, interpolation=cv2.INTER_AREA)
        weight = cv2.resize(weight, size, interpolation=cv2.INTER_AREA)
        colour /= np.maximum(weight[..., None], 1.0e-15)
    for fine, mask in reversed(layers):
        colour = cv2.resize(colour, mask.shape[::-1], interpolation=cv2.INTER_LINEAR)
        valid = mask > 0
        colour[valid] = fine[valid]
    return colour


def lanczos3(data, shape):
    """Separable 6-tap filter, pixel-centred, with a local ringing limiter."""
    src = data
    for axis, size in enumerate(shape):
        if size == src.shape[axis]:
            continue
        a = np.moveaxis(src, axis, 0)
        coord = (np.arange(size) + 0.5) * len(a) / size - 0.5
        taps = np.floor(coord).astype(int)[:, None] + np.arange(-2, 4)
        d = coord[:, None] - taps
        weights = np.sinc(d) * np.sinc(d / 3)
        weights /= weights.sum(1, keepdims=True)
        taps = taps.clip(0, len(a) - 1)
        result = np.empty((size, *a.shape[1:]), np.float32)
        for i in range(size):
            samples = a[taps[i]]
            row = np.tensordot(weights[i].astype(np.float32), samples, axes=1)
            result[i] = np.clip(row, samples.min(0), samples.max(0))
        src = np.moveaxis(result, 0, axis)
    return src


def nearest(mask, select):
    indices = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return tuple(index[select] for index in indices)


def type_mask(key, shape, folder):
    """Project 4x vector outlines into a native image quadrilateral."""
    legend = key == "P08"
    fontname = "NotoSans-CondensedMediumItalic.ttf" if legend else "NotoSans-ExtraCondensedBold.ttf"
    path = Path(folder) / fontname
    text, points = {
        "P08": ("ПУСК", [(1639, 1495), (2139, 1508), (2142, 1628), (1623, 1618)]),
        "P01": ("04", [(1730, 1810), (1854, 1809), (1857, 1835), (1733, 1836)]),
        "P03": ("04", [(1730, 1810), (1854, 1809), (1857, 1835), (1733, 1836)]),
        "P02": ("04", [(1573, 1698), (1638, 1695), (1638, 1718), (1573, 1721)]),
    }[key]
    font = ImageFont.truetype(str(path), 512)
    left, top, right, bottom = font.getbbox(text)
    image = Image.new("L", (right - left, bottom - top))
    draw = ImageDraw.Draw(image)
    draw.text((-left, -top), text, font=font, fill=255)
    if not legend:
        # Cut stencil bridges through each counter in the vector-derived face.
        for i in range(len(text)):
            centre = (font.getlength(text[:i]) + font.getlength(text[: i + 1])) / 2
            draw.rectangle((centre - 10, 0, centre + 10, image.height), fill=0)
    pts = np.float32(points)
    x, y, w, h = cv2.boundingRect(pts)
    src = np.float32([(0, 0), (image.width, 0), (image.width, image.height), (0, image.height)])
    matrix = cv2.getPerspectiveTransform(src, (pts - [x, y]).astype(np.float32) * 4)
    projected = cv2.warpPerspective(np.asarray(image), matrix, (4 * w, 4 * h))
    mask = np.zeros(shape, np.float32)
    mask[y : y + h, x : x + w] = cv2.resize(projected, (w, h), interpolation=cv2.INTER_AREA) / 255.0
    return mask, {
        "file": fontname,
        "licence": "OFL-1.1",
        "sha256": sha(path),
        "text": text,
        "treatment": "engineering italic" if legend else "bridged stencil",
    }


def acrylic_tint(rgb, glass):
    """Keep a common optical dye across layers, including opaque overlaps.

    Preserve the red-channel surface detail and measured transmission. Limit
    luminance variation across the pane before its edges inherit unrelated
    bright/dark streaks from distant opaque texels.
    """
    from verify_assets import LUMA, decode, display

    colour = display(rgb[glass])
    y = colour @ LUMA
    ref = np.median(y)
    dye = colour * (ref / np.maximum(0.001, y))[:, None]
    dye[:, 0] = np.clip(0.28 * dye[:, 0] + 0.72 * colour[:, 0], 0.1, 0.9)
    dye[:, 2] = np.clip(dye[:, 2], 0.05, 0.19)
    dye[:, 1] = (ref - dye[:, 0] * LUMA[0] - dye[:, 2] * LUMA[2]) / LUMA[1]
    dye *= np.clip(1 + (y - ref)[:, None] * 0.30, 0.98, 1.02)
    rgb[glass] = decode(np.clip(dye, 0, 1))


def limit_fringe(rgb, alpha):
    """Constrain only out-of-gamut edge luminance, retaining opacity and chroma where possible."""
    from verify_assets import BACKGROUNDS, LUMA, decode, display

    edge = (alpha > 0) & (alpha < 1)
    if not edge.any():
        return
    require((alpha == 1).any(), "no opaque interior")
    ref = rgb[nearest(alpha == 1, edge)]
    fg = display(ref) @ LUMA
    tint = rgb[edge].astype(float)
    coverage = alpha[edge, None].astype(float)
    background = decode(BACKGROUNDS)
    y = BACKGROUNDS @ LUMA
    # Leave headroom for conversion of both alpha and premultiplied RGB to UNORM16.
    lo = np.minimum(fg[:, None], y) - 1.8 / 255
    hi = np.maximum(fg[:, None], y) + 1.8 / 255

    def measure(c, a):
        return np.stack([display(c * a + (1 - a) * b) @ LUMA for b in background], axis=1)

    observed = measure(tint, coverage)
    adjust = ((observed < lo) | (observed > hi)).any(1)
    if not adjust.any():
        rgb[edge] = tint
        return
    c, a, lo, hi = tint[adjust], coverage[adjust], lo[adjust], hi[adjust]

    # Search for the nearest admissible exposure along the RGB ray. Fade
    # to white only after the dominant channel has reached the gamut wall.
    def solve(colour):
        top = colour.max(1, keepdims=True)
        chroma = colour / np.maximum(top, 1.0e-8)

        def expose(gain):
            return chroma * np.minimum(gain, 1) + (1 - chroma) * np.maximum(0, gain - 1)

        low = np.zeros_like(top)
        high = np.full_like(top, 2)
        for _ in range(14):
            gain = (low + high) * 0.5
            levels = measure(expose(gain), a)
            up = (levels < lo).any(1, keepdims=True)
            down = (levels > hi).any(1, keepdims=True)
            low = np.where(up | (~down & (gain < top)), gain, low)
            high = np.where(down | (~up & (gain >= top)), gain, high)
        return expose((low + high) * 0.5)

    corrected = solve(c)
    levels = measure(corrected, a)
    conflict = ((levels < lo - 0.0003) | (levels > hi + 0.0003)).any(1)
    if conflict.any():
        a, lo, hi = a[conflict], lo[conflict], hi[conflict]
        corrected[conflict] = solve(ref[adjust][conflict].astype(float))
    tint[adjust] = corrected
    rgb[edge] = tint
