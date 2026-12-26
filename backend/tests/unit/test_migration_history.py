"""Graph validator unit tests using temporary source fixtures only."""
from pathlib import Path
import tempfile
import unittest

from scripts.database.validate_migration_history import Revision, analyze_graph, read_history


def revision(name, parents=(), dependencies=()):
    return Revision(name, tuple(parents), tuple(dependencies), Path(name + ".py"))


class MigrationHistoryTests(unittest.TestCase):
    def test_valid_merge(self):
        revs = {r.name: r for r in (revision("a"), revision("b"), revision("head", ("a", "b")))}
        roots, heads, errors = analyze_graph(revs)
        self.assertEqual(roots, ["a", "b"])
        self.assertEqual(heads, ["head"])
        self.assertEqual(errors, [])

    def test_missing_parent(self):
        _, _, errors = analyze_graph({"head": revision("head", ("absent",))})
        self.assertTrue(any("missing referenced revision" in error for error in errors))

    def test_cycle(self):
        _, _, errors = analyze_graph({"a": revision("a", ("b",)), "b": revision("b", ("a",))})
        self.assertTrue(any("cycle detected" in error for error in errors))

    def test_multiple_unmerged_heads(self):
        _, heads, errors = analyze_graph({"a": revision("a"), "b": revision("b")})
        self.assertEqual(heads, ["a", "b"])
        self.assertTrue(any("Expected one migration head" in error for error in errors))

    def test_annotated_revision_and_table_detection_without_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "one.py").write_text(
                "revision: str = 'r1'\ndown_revision = None\n"
                "def upgrade():\n    op.create_table('example')\n",
                encoding="utf-8",
            )
            revs, tables, errors = read_history(directory)
            self.assertEqual(set(revs), {"r1"})
            self.assertEqual(tables, {"example"})
            self.assertEqual(errors, [])

    def test_duplicate_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in ("one.py", "two.py"):
                (directory / name).write_text("revision = 'same'\ndown_revision = None\n", encoding="utf-8")
            _, _, errors = read_history(directory)
            self.assertTrue(any("duplicate revision" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
