from __future__ import annotations

import unittest

from sapling.core.policy.scoring import classify_request, score_request


class ScoringTests(unittest.TestCase):
    def test_classify_request_marks_complex_change(self) -> None:
        classified = classify_request("architecture refactor for multi-file handoff")
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_score_request_prefers_history_for_default_path(self) -> None:
        classified = classify_request("fix typo")
        scored = score_request(classified, has_history=True)
        self.assertLess(scored["complexity_score"], 0.5)
        self.assertLess(scored["risk_score"], 0.5)

    def test_classify_request_marks_explicit_multi_file_replace_as_complex(self) -> None:
        classified = classify_request('replace "old" with "new" in foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_write_as_complex(self) -> None:
        classified = classify_request('write "alpha" to foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_allows_quoted_single_target_write_path_with_and_in_filename(self) -> None:
        classified = classify_request('write "alpha" to "docs/foo.py and notes.txt"')
        self.assertFalse(classified["requires_escalation"])

    def test_classify_request_marks_nested_multi_file_write_as_complex(self) -> None:
        classified = classify_request('write "alpha" to docs/foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_overwrite_as_complex(self) -> None:
        classified = classify_request('overwrite foo.py and bar.py with "alpha"')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_allows_quoted_single_target_overwrite_with_and_in_filename(self) -> None:
        classified = classify_request('overwrite "docs/foo.py and notes.txt" with "alpha"')
        self.assertFalse(classified["requires_escalation"])

    def test_classify_request_marks_explicit_multi_file_delete_as_complex(self) -> None:
        classified = classify_request('delete foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_allows_quoted_single_target_delete_with_and_in_filename(self) -> None:
        classified = classify_request('delete "docs/foo.py and notes.txt"')
        self.assertFalse(classified["requires_escalation"])

    def test_classify_request_marks_explicit_multi_file_rename_as_complex(self) -> None:
        classified = classify_request('rename foo.py and bar.py to baz.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_move_as_complex(self) -> None:
        classified = classify_request('move foo.py and bar.py to baz.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_copy_as_complex(self) -> None:
        classified = classify_request('copy foo.py and bar.py to baz.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_insert_as_complex(self) -> None:
        classified = classify_request('insert "beta" after "alpha" in foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_insert_before_as_complex(self) -> None:
        classified = classify_request('insert "beta" before "alpha" in foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_replace_all_as_complex(self) -> None:
        classified = classify_request('replace all "alpha" with "beta" in foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_section_replace_as_complex(self) -> None:
        classified = classify_request('replace text between "BEGIN" and "END" with "body" in foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_prepend_as_complex(self) -> None:
        classified = classify_request('prepend "beta" to foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_marks_explicit_multi_file_replace_all_as_complex(self) -> None:
        classified = classify_request('replace all "alpha" with "beta" in foo.py and bar.py')
        self.assertTrue(classified["requires_escalation"])
        self.assertEqual(classified["complexity"], "high")

    def test_classify_request_allows_single_file_rename(self) -> None:
        classified = classify_request('rename notes.txt to renamed.txt')
        self.assertFalse(classified["requires_escalation"])

    def test_classify_request_allows_quoted_single_target_rename_with_and_in_filename(self) -> None:
        classified = classify_request('rename "docs/foo.py and notes.txt" to renamed.txt')
        self.assertFalse(classified["requires_escalation"])

    def test_classify_request_allows_quoted_single_target_rename_with_to_in_filename(self) -> None:
        classified = classify_request('rename "docs/a to b.txt" to "docs/renamed.txt"')
        self.assertFalse(classified["requires_escalation"])


if __name__ == "__main__":
    unittest.main()
