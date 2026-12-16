
from pathlib import Path
import csv
import sys
import traceback

import nibabel as nib
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "parkinson_ds004471"
)

REPORT_DIR = PROJECT_ROOT / "data" / "reports"
REPORT_FILE = REPORT_DIR / "parkinson_mri_qc_report.csv"


def inspect_mri(file_path):
    """Inspect one NIfTI MRI file and return QC metadata."""

    result = {
        "file": file_path.name,
        "subject": file_path.parts[-3],
        "status": "ERROR",
        "error": "",
    }

    try:
        image = nib.load(str(file_path))
        header = image.header

        data = image.get_fdata(dtype=np.float32)

        if data.ndim != 3:
            raise ValueError(
                f"Expected 3D MRI, got {data.ndim}D"
            )

        finite_mask = np.isfinite(data)
        valid = bool(finite_mask.all())

        finite_values = data[finite_mask]

        if finite_values.size == 0:
            raise ValueError("No finite intensity values")

        zooms = header.get_zooms()[:3]
        affine = image.affine

        result.update({
            "status": "VALID" if valid else "WARNING",
            "dimensions": "x".join(map(str, image.shape)),
            "voxel_x_mm": float(zooms[0]),
            "voxel_y_mm": float(zooms[1]),
            "voxel_z_mm": float(zooms[2]),
            "orientation": "".join(
                nib.aff2axcodes(affine)
            ),
            "datatype": str(header.get_data_dtype()),
            "finite_values": int(finite_values.size),
            "nonfinite_values": int(
                data.size - finite_values.size
            ),
            "intensity_min": float(finite_values.min()),
            "intensity_max": float(finite_values.max()),
            "intensity_mean": float(finite_values.mean()),
            "intensity_std": float(finite_values.std()),
        })

    except Exception as exc:
        result["error"] = str(exc)

    return result


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    files = sorted(
        DATA_DIR.glob("sub-*/anat/*.nii.gz")
    )

    if not files:
        print("ERROR: No MRI files found.")
        sys.exit(1)

    print(f"Found {len(files)} MRI files.")
    print("Starting quality inspection...\n")

    results = []

    for index, file_path in enumerate(files, start=1):
        result = inspect_mri(file_path)
        results.append(result)

        print(
            f"[{index}/{len(files)}] "
            f"{result['subject']}: {result['status']}"
        )

    fieldnames = sorted({
        key
        for result in results
        for key in result.keys()
    })

    with REPORT_FILE.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as csv_file:

        writer = csv.DictWriter(
            csv_file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(results)

    valid_count = sum(
        item["status"] == "VALID"
        for item in results
    )

    warning_count = sum(
        item["status"] == "WARNING"
        for item in results
    )

    error_count = sum(
        item["status"] == "ERROR"
        for item in results
    )

    print("\n========== MRI QC SUMMARY ==========")
    print(f"Total scans:   {len(results)}")
    print(f"Valid scans:   {valid_count}")
    print(f"Warnings:      {warning_count}")
    print(f"Errors:        {error_count}")
    print(f"\nReport saved to:\n{REPORT_FILE}")


if __name__ == "__main__":
    main()
