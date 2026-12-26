"""Small synthetic regressions; runnable without Torch or the API stack."""
import importlib.util
import json
import tempfile
import unittest
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2] / "app" / "services" / "training"


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


split = load_module("research_split")
ModelRegistry = load_module("model_registry").ModelRegistry


class ResearchSplitTests(unittest.TestCase):
    def setUp(self):
        self.ids = np.repeat(np.arange(80), 3).astype(str)
        self.a = np.repeat(np.arange(80) % 4 // 2, 3)
        self.p = np.repeat(np.arange(80) % 2, 3)

    def test_strict_ids(self):
        for ids in (None, ["ok", None], ["ok", " "], ["ok"]):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                split.require_patient_ids(ids, 2)
        self.assertEqual(split.require_patient_ids(["001", " 001 "], 2).tolist(), ["001", "001"])

    def test_label_fail_closed(self):
        for frame in (
            pd.DataFrame({"age": [60, 70]}),
            pd.DataFrame({"alzheimer_label": [0, 1]}),
            pd.DataFrame({"alzheimer_label": [0, 2], "parkinson_label": [1, 0]}),
            pd.DataFrame({"alzheimer_label": [None, 1], "parkinson_label": [1, 0]}),
            pd.DataFrame({"diagnosis": ["Parkinson", "unknown"]}),
        ):
            with self.subTest(frame=frame.columns.tolist()), self.assertRaises(ValueError):
                split.dual_labels(frame)

    def test_diagnosis_map(self):
        a, p = split.dual_labels(pd.DataFrame({"diagnosis": ["Normal", "Alzheimer", "Parkinson"]}))
        self.assertEqual(a.tolist(), [0, 1, 0])
        self.assertEqual(p.tolist(), [0, 0, 1])

    def test_group_holdout_is_deterministic_and_disjoint(self):
        parts = split.holdout_indices(self.ids, self.a, self.p, seed=7)
        again = split.holdout_indices(self.ids, self.a, self.p, seed=7)
        groups = [set(self.ids[idx]) for idx in parts]
        self.assertEqual(set.union(*groups), set(self.ids))
        self.assertTrue(all(not left & right for left, right in combinations(groups, 2)))
        for first, second in zip(parts, again):
            np.testing.assert_array_equal(first, second)
            self.assertEqual(set(self.a[first]), {0, 1})
            self.assertEqual(set(self.p[first]), {0, 1})

    def test_cv_never_uses_holdout_participants(self):
        train, val, test = split.holdout_indices(self.ids, self.a, self.p)
        held_out = set(self.ids[np.r_[val, test]])
        for i, j in split.fold_indices(self.ids[train], self.a[train], self.p[train], n_splits=4):
            self.assertTrue(set(self.ids[train[i]]).isdisjoint(self.ids[train[j]]))
            self.assertTrue(set(self.ids[train[np.r_[i, j]]]).isdisjoint(held_out))

    def test_no_single_class_or_empty_partition(self):
        with self.assertRaises(ValueError):
            split.holdout_indices(self.ids, np.zeros(len(self.ids)), self.p)
        with self.assertRaises(ValueError):
            split.fold_indices(self.ids, self.a, self.p, n_splits=100)


class ResearchRegistryTests(unittest.TestCase):
    def test_metrics_and_force_cannot_activate(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            artifact = root / "fixture.pth"
            artifact.write_bytes(b"fixture")
            path = root / "registry.json"
            registry = ModelRegistry(path)
            scores = {"alzheimer_auc_roc": 0.99, "parkinson_auc_roc": 0.99}
            out = registry.register_and_maybe_activate(artifact, {}, scores, version="research-v1")
            self.assertTrue(out["registered"])
            self.assertFalse(out["activated"])
            self.assertFalse(registry.set_active_model("research-v1"))
            self.assertIsNone(ModelRegistry(path).get_active_model())
            self.assertTrue(ModelRegistry(path).get_model("research-v1")["not_for_clinical_use"])
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                registry.register_and_maybe_activate(artifact, {}, scores, force=True)
            self.assertEqual(before, path.read_bytes())

    def test_corrupt_registry_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "registry.json"
            p.write_text("invalid json")
            with self.assertRaises(ValueError):
                ModelRegistry(p)
            self.assertEqual(p.read_text(), "invalid json")

    def test_research_registry_does_not_replace_existing_serving_registry(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            serving = root / "serving.json"
            serving.write_text(json.dumps({"models": [], "current_model": None}))
            prior = serving.read_bytes()
            registry = ModelRegistry(root / "research.json")
            registry.register_model(root / "fixture.pth", {}, version="experiment")
            self.assertEqual(serving.read_bytes(), prior)
            self.assertIsNone(registry.get_active_model())


if __name__ == "__main__":
    unittest.main()
