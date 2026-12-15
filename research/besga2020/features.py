"""Research-only T1 feature extraction. No anatomical registration or segmentation."""
from pathlib import Path
import numpy as np
import nibabel as nib

FEATURE_VERSION = "canonical-positive-p01-p99-grid-4x4x2-v1"


def image_features(path):
    image = nib.as_closest_canonical(nib.load(str(path)))
    volume = image.get_fdata(dtype=np.float32)
    if volume.ndim != 3 or min(volume.shape) < 4 or not np.isfinite(volume).all():
        raise ValueError(f"Invalid 3D image: {Path(path).name}")
    positive = volume[volume > 0]
    if positive.size < 100:
        raise ValueError("Insufficient positive image voxels")
    low, high = np.percentile(positive, [1, 99])
    if high <= low:
        raise ValueError("Degenerate image intensity range")
    volume = np.clip((volume - low) / (high - low), 0, 1)
    # Equal voxel-fraction blocks. These are not anatomical regions.
    blocks = []
    for x in np.array_split(volume, 4, axis=0):
        for y in np.array_split(x, 4, axis=1):
            for z in np.array_split(y, 2, axis=2):
                blocks.append(float(z.mean()))
    return np.asarray(blocks, dtype=np.float32)


def clinical_vector(age, image):
    image = np.asarray(image, dtype=np.float32)
    if image.shape != (32,) or not np.isfinite(image).all() or not np.isfinite(age):
        raise ValueError("Expected finite age and 32 image features")
    # Only age and image slots are observed. Other slots remain masked after scaling.
    return np.concatenate(([float(age)], image)).astype(np.float32)
