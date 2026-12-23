"""Tests exercise invented path metadata only, not medical data."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("validate_layout", Path(__file__).resolve().parents[1] / "scripts" / "validate_layout.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class LayoutTest(unittest.TestCase):
    def setUp(self):
        self.old = "data/legacy/sample.csv"
        self.new = "data/synthetic/samples/sample.csv"
        self.blob = {"sha": "a" * 40, "mode": "100644", "size": 20}
        self.model = "models/laboratory/checkpoint.pth"
        self.drift = "models/laboratory/drift.json"
        self.catalog = {
            "fixtures": [{"legacy_path": self.old, "path": self.new, "git_blob_sha": self.blob["sha"], "mode": "100644", "bytes": 20}],
            "groups": [{"legacy_prefix": "data/legacy/", "path": "data/synthetic/samples/", "count": 1, "bytes": 20}],
            "retained": {"model_artifacts": [], "raw_research_metadata_files": 0},
        }
        self.tracked = {self.new: self.blob, self.model: {}, self.drift: {}}
        self.registry = {"laboratory_model": {"model_path": self.model}}
        self.evidence = {"source_csv": self.old, "checkpoint": self.model, "drift_reference": self.drift, "not_clinical_validation": True}

    def check(self):
        return module.validate(self.catalog, self.tracked, self.registry, self.evidence)

    def test_valid_alias(self):
        self.assertEqual(self.check(), [])

    def test_changed_blob(self):
        self.tracked[self.new] = {**self.blob, "sha": "b" * 40}
        self.assertTrue(any("changed snapshot" in e for e in self.check()))

    def test_old_path(self):
        self.tracked[self.old] = self.blob
        self.assertTrue(any("Obsolete" in e for e in self.check()))

    def test_local_output(self):
        self.tracked["data/local/collection/example.csv"] = self.blob
        self.assertTrue(any("Local collection" in e for e in self.check()))

    def test_missing_evidence(self):
        self.evidence["source_csv"] = "missing.csv"
        self.assertTrue(any("cannot be resolved" in e for e in self.check()))

    def test_truncated_tree(self):
        with self.assertRaises(ValueError):
            module.tree_entries({"truncated": True, "tree": []})


if __name__ == "__main__":
    unittest.main()
