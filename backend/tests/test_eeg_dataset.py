from pathlib import Path

import pytest

from app.services.eeg.dataset import LABELS, load_participants


def test_ds004504_group_codes_match_dataset_documentation():
    assert LABELS == {"A": "AD", "C": "CN", "F": "FTD"}


def test_load_participants_maps_real_tsv_codes(tmp_path: Path):
    participants = tmp_path / "participants.tsv"
    participants.write_text(
        "participant_id\tGender\tAge\tGroup\tMMSE\n"
        "sub-001\tF\t57\tA\t16\n"
        "sub-037\tM\t57\tC\t30\n"
        "sub-066\tM\t73\tF\t20\n",
        encoding="utf-8",
    )
    assert load_participants(participants) == {
        "sub-001": "AD",
        "sub-037": "CN",
        "sub-066": "FTD",
    }


def test_unknown_group_is_rejected(tmp_path: Path):
    participants = tmp_path / "participants.tsv"
    participants.write_text("participant_id\tGroup\nsub-001\tX\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Unknown Group"):
        load_participants(participants)
