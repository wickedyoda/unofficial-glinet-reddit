#!/usr/bin/env python3
"""Tests for validate_automod.py - each case is a defect seen in real rule files."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import validate_automod as v

REPO_ROOT = Path(__file__).resolve().parent.parent
SPEC = REPO_ROOT / "automod_scripts" / "reddit_automod_rules.md"


def check(text: str) -> list[str]:
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as handle:
        handle.write(text)
        path = Path(handle.name)
    try:
        return v.validate(path, SPEC)
    finally:
        path.unlink()


class ValidateAutomodTests(unittest.TestCase):
    def test_valid_rule_is_accepted(self) -> None:
        self.assertEqual(check("type: submission\naction: remove\n"), [])

    def test_duplicate_key_is_rejected(self) -> None:
        issues = check("type: submission\naction: remove\naction: spam\n")
        self.assertTrue(any("duplicate key" in issue for issue in issues), issues)

    def test_decorative_separator_is_rejected(self) -> None:
        issues = check("########\ntype: submission\naction: remove\n")
        self.assertTrue(any("Decorative hash separator" in issue for issue in issues), issues)

    def test_invalid_type_is_rejected(self) -> None:
        issues = check("type: ban submission\naction: remove\n")
        self.assertTrue(any("invalid `type`" in issue for issue in issues), issues)

    def test_invalid_action_is_rejected(self) -> None:
        issues = check("type: submission\naction: delete\n")
        self.assertTrue(any("invalid `action`" in issue for issue in issues), issues)

    def test_boolean_key_given_a_string_is_rejected(self) -> None:
        issues = check('type: submission\naction: remove\nauthor:\n  is_contributor: "false"\n')
        self.assertTrue(any("must be true/false" in issue for issue in issues), issues)

    def test_numeric_key_given_a_string_is_rejected(self) -> None:
        issues = check('type: text submission\nbody_shorter_than: "250"\naction: remove\n')
        self.assertTrue(any("must be numeric" in issue for issue in issues), issues)

    def test_non_mapping_document_is_rejected(self) -> None:
        issues = check("- type: submission\n  action: remove\n")
        self.assertTrue(any("must be a mapping" in issue for issue in issues), issues)

    def test_trailing_separator_is_an_empty_document(self) -> None:
        issues = check("type: submission\naction: remove\n---\n")
        self.assertTrue(any("empty YAML document" in issue for issue in issues), issues)

    def test_parent_submission_requires_comment_type(self) -> None:
        issues = check("type: submission\nparent_submission:\n  action: remove\naction: remove\n")
        self.assertTrue(any("`parent_submission` can only be used" in issue for issue in issues), issues)

    def test_nested_parent_submission_action_is_validated(self) -> None:
        issues = check(
            "type: comment\nparent_submission:\n  action: delete\naction: remove\n"
        )
        self.assertTrue(
            any("invalid `parent_submission.action`" in issue for issue in issues), issues
        )

    def test_yaml_merge_key_does_not_crash_the_loader(self) -> None:
        issues = check(
            "type: submission\naction: remove\nauthor:\n"
            "  <<: &base\n    is_contributor: false\n  account_age: \"< 5 days\"\n"
        )
        self.assertFalse(
            any("yaml.org,2002:merge" in issue for issue in issues),
            f"merge keys must be flattened, got: {issues}",
        )

    def test_repository_rule_files_pass(self) -> None:
        for rule_file in sorted(REPO_ROOT.glob("automod_scripts/*.yaml")):
            with self.subTest(rule_file=rule_file.name):
                self.assertEqual(v.validate(rule_file, SPEC), [])


if __name__ == "__main__":
    unittest.main()
