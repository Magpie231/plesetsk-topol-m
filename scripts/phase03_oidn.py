"""Isolated OpenImageDenoise RT worker for Blender builds without built-in OIDN."""

import sys
from pathlib import Path

import numpy as np


def filter_key(folder, library):
    if library:
        sys.path.insert(0, library)
    import oidn

    assert oidn.oidn_version == "1.4.3"
    src = np.ascontiguousarray(np.load(folder / "source.npy"), dtype=np.float32)
    h, w, channels = src.shape
    assert channels == 3
    dest = np.empty_like(src)
    device = oidn.NewDevice()
    oidn.CommitDevice(device)
    filt = oidn.NewFilter(device, "RT")
    try:
        for name, pixels in (("color", src), ("output", dest)):
            oidn.SetSharedFilterImage(filt, name, pixels, oidn.FORMAT_FLOAT3, w, h)
        oidn.CommitFilter(filt)
        oidn.ExecuteFilter(filt)
        if oidn.GetDeviceError(device) or not np.isfinite(dest).all():
            raise RuntimeError("OIDN failed")
    finally:
        oidn.ReleaseFilter(filt)
        oidn.ReleaseDevice(device)
    np.save(folder / "denoised.npy", dest)


if __name__ == "__main__":
    filter_key(Path(sys.argv[1]), sys.argv[2])
