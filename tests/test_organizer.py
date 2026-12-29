import json
import tempfile
import unittest
from pathlib import Path

from file_organizer.organizer import (
    build_plan,
    classify_file,
    execute_plan,
    find_duplicates,
    load_categories,
    unique_destination,
)


class OrganizerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        config_dir = self.root / "config"
        config_dir.mkdir()
        self.config = config_dir / "categories.json"
        self.config.write_text(json.dumps({"Images": [".jpg", ".png"], "Docs": [".pdf"]}))
        self.categories = load_categories(self.config)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_classifies_case_insensitively(self):
        self.assertEqual(classify_file(Path("PHOTO.JPG"), self.categories), "Images")
        self.assertEqual(classify_file(Path("notes.pdf"), self.categories), "Docs")
        self.assertEqual(classify_file(Path("data.bin"), self.categories), "Other")

    def test_plan_does_not_move_files(self):
        photo = self.root / "photo.jpg"
        photo.write_text("image")
        plan = build_plan(self.root, self.categories)
        self.assertEqual(len(plan), 1)
        self.assertTrue(photo.exists())
        self.assertEqual(plan[0].category, "Images")

    def test_dry_run_keeps_original(self):
        note = self.root / "notes.pdf"
        note.write_text("hello")
        plan = build_plan(self.root, self.categories)
        results = execute_plan(plan, apply=False)
        self.assertEqual(results[0].status, "PREVIEW")
        self.assertTrue(note.exists())

    def test_apply_moves_file(self):
        photo = self.root / "photo.jpg"
        photo.write_text("image")
        plan = build_plan(self.root, self.categories)
        results = execute_plan(plan, apply=True)
        self.assertEqual(results[0].status, "MOVED")
        self.assertTrue((self.root / "Images" / "photo.jpg").exists())
        self.assertFalse(photo.exists())

    def test_collision_gets_suffix(self):
        folder = self.root / "Images"
        folder.mkdir()
        (folder / "photo.jpg").write_text("existing")
        candidate = unique_destination(folder / "photo.jpg")
        self.assertEqual(candidate.name, "photo_1.jpg")

    def test_duplicate_detection(self):
        first = self.root / "one.txt"
        second = self.root / "two.txt"
        first.write_text("same content")
        second.write_text("same content")
        groups = find_duplicates(self.root)
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(next(iter(groups.values()))), 2)


if __name__ == "__main__":
    unittest.main()
