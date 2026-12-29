import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import study_pack as sp

CLI = Path(__file__).resolve().parents[1] / "study_pack.py"


class ParserTests(unittest.TestCase):
    def test_bilingual_markers_and_sources(self):
        text = "# Python\n## List\n问：列表可变吗？\n答：可变。\nQ: Tuple mutable?\nA: No."
        cards, issues = sp.parse_note("notes.md", text)
        self.assertEqual(issues, [])
        self.assertEqual([(c.question, c.answer, c.line, c.topic) for c in cards], [
            ("列表可变吗？", "可变。", 3, "Python / List"),
            ("Tuple mutable?", "No.", 5, "Python / List"),
        ])

    def test_code_fence_is_preserved_not_parsed(self):
        text = "# Topic\nQ: Show code\nA:\n```python\n# heading?\nQ: not a card\nA: not a marker\n```\nQ: Next?\nA: Yes"
        cards, issues = sp.parse_note("x.md", text)
        self.assertEqual(issues, [])
        self.assertEqual(len(cards), 2)
        self.assertIn("Q: not a card", cards[0].answer)
        self.assertIn("# heading?", cards[0].answer)

    def test_ordinary_fenced_example_not_card(self):
        text = "```text\nQ: example\nA: example\n```\n# Topic\nQ: Actual\nA: answer"
        cards, issues = sp.parse_note("x.md", text)
        self.assertEqual(issues, [])
        self.assertEqual([c.question for c in cards], ["Actual"])

    def test_missing_or_orphan_answer(self):
        cards, issues = sp.parse_note("x.txt", "A: orphan\nQ: Missing\n# new topic\nQ: \nA: response\nQ: Good\nA: yes")
        self.assertEqual(len(cards), 1)
        self.assertEqual(len(issues), 3)
        self.assertIn("x.txt:1", issues[0])
        self.assertIn("x.txt:2", issues[1])

    def test_multiline_answer_and_question(self):
        cards, issues = sp.parse_note("a.md", "Q: First line\nsecond line\nA: first\nsecond\n\nthird\n## next")
        self.assertEqual(issues, [])
        self.assertEqual(cards[0].question, "First line\nsecond line")
        self.assertEqual(cards[0].answer, "first\nsecond\n\nthird")

    def test_duplicate_normalized_question(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "a.md").write_text("Q: What  is Python?\nA: A language", encoding="utf-8")
            (p / "b.txt").write_text("Q: what is python?\nA: A language", encoding="utf-8")
            notes, cards, issues = sp.read_notes(p)
            self.assertEqual(len(notes), 2)
            self.assertEqual(len(cards), 1)
            self.assertIn("duplicate question", issues[0])


class RenderTests(unittest.TestCase):
    def test_quiz_does_not_include_answer_and_index_matches(self):
        cards = [sp.Card("First?", "SECRET ONE", "a.md", 1, "Topic"), sp.Card("Second?", "SECRET TWO", "b.md", 2, "Topic")]
        notes = [sp.Note("a.md", "Original source")]
        out = sp.render(notes, cards, 7)
        self.assertNotIn("SECRET", out["quiz.md"])
        self.assertIn("SECRET ONE", out["answers.md"])
        self.assertIn("Original source", out["review.md"])
        index = json.loads(out["index.json"])
        rows = list(csv.DictReader(out["flashcards.csv"].splitlines()))
        self.assertEqual(index["card_count"], 2)
        self.assertEqual([r["question"] for r in rows], [c["question"] for c in index["cards"]])
        self.assertEqual(out, sp.render(notes, cards, 7))

    def test_notes_without_cards(self):
        out = sp.render([sp.Note("plain.txt", "Python notes")], [])
        self.assertEqual(json.loads(out["index.json"])["card_count"], 0)
        self.assertIn("Python notes", out["review.md"])

    def test_detection_of_output_inside_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                sp.write_pack(root, root / "output", sp.render([], []), False)


class CLITests(unittest.TestCase):
    def call(self, *args):
        return subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True)

    def test_real_command_and_overwrite_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            notes = root / "notes"
            notes.mkdir()
            (notes / "one.md").write_text("# Topic\nQ: What is 2+2?\nA: 4", encoding="utf-8")
            out = root / "output"
            check = self.call("check", notes)
            self.assertEqual(check.returncode, 0, check.stderr)
            result = self.call("build", notes, "--out", out, "--seed", "7")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(set(p.name for p in out.iterdir()), set(sp.OUTPUTS))
            self.assertEqual(json.loads((out / "index.json").read_text(encoding="utf-8"))["card_count"], 1)
            old = (out / "answers.md").read_bytes()
            self.assertEqual(self.call("build", notes, "--out", out).returncode, 2)
            self.assertEqual((out / "answers.md").read_bytes(), old)
            self.assertEqual(self.call("build", notes, "--out", out, "--force").returncode, 0)

    def test_bad_note_fails_without_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            note = root / "broken.txt"
            note.write_text("Q: no answer", encoding="utf-8")
            out = root / "output"
            result = self.call("build", note, "--out", out)
            self.assertEqual(result.returncode, 1)
            self.assertIn("missing answer", result.stderr)
            self.assertFalse(out.exists())

    def test_no_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.call("check", tmp)
            self.assertEqual(result.returncode, 2)
            self.assertIn("No Markdown/text notes", result.stderr)


if __name__ == "__main__":
    unittest.main()
