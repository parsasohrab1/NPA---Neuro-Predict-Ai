"""Synthetic image compatibility checks. No external files or clinical data."""

from io import BytesIO

import numpy as np
import pytest
from PIL import Image
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, MRImageStorage, generate_uid
from torchvision.transforms.functional import pil_to_tensor

from app.services.image_processing_service import ImageProcessingService

pytestmark = pytest.mark.unit


def test_signed_dicom_round_trip(tmp_path):
    pixels = np.array([[-1024, -1, 0], [1, 42, 2047]], dtype="<i2")
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds.SOPClassUID = MRImageStorage
    ds.SOPInstanceUID = generate_uid()
    ds.Modality = "MR"
    ds.PixelSpacing = [0.5, 0.75]
    ds.Rows, ds.Columns = pixels.shape
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    ds.BitsAllocated = ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 1
    ds.PixelData = pixels.tobytes()
    path = tmp_path / "synthetic.dcm"
    ds.save_as(path, enforce_file_format=True)
    actual, meta = ImageProcessingService().load_dicom(str(path))
    np.testing.assert_array_equal(actual, pixels)
    assert actual.dtype == pixels.dtype
    assert meta["pixel_spacing"] == [0.5, 0.75]
    assert (meta["rows"], meta["columns"]) == pixels.shape


def test_dicom_error_log_omits_file_name(tmp_path, caplog):
    path = tmp_path / "private-case-123.dcm"
    with pytest.raises(FileNotFoundError):
        ImageProcessingService().load_dicom(str(path))
    assert "FileNotFoundError" in caplog.text
    assert path.name not in caplog.text


def test_png_to_torchvision_preserves_channels():
    pixels = np.arange(18, dtype=np.uint8).reshape(2, 3, 3)
    stream = BytesIO()
    Image.fromarray(pixels).save(stream, format="PNG")
    stream.seek(0)
    with Image.open(stream) as image:
        tensor = pil_to_tensor(image)
    np.testing.assert_array_equal(tensor.numpy(), pixels.transpose(2, 0, 1))
