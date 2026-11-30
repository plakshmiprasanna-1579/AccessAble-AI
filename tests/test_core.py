import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scanner.wcag_mapper import map_wcag
from scanner.unified_issue_engine import analyze_unified_issues
from scanner.score_calculator import calculate_accessibility_score
from scanner.url_validator import is_safe_url
from ai_engine.fix_generator import _parse_json_response
from reports.pdf_generator import generate_pdf_report
import database.db as database


class CoreTests(unittest.TestCase):
    def test_known_wcag_mapping(self):
        result = map_wcag("image-alt", [])
        self.assertEqual(result["criteria"], ["1.1.1"])
        self.assertEqual(result["confidence"], "high")

    def test_wcag_tag_mapping(self):
        result = map_wcag("unlisted-rule", ["wcag143", "wcag2aa"])
        self.assertIn("1.4.3", result["criteria"])
        self.assertEqual(result["level"], "AA")
        self.assertEqual(result["confidence"], "medium")

    def test_custom_and_axe_duplicate_is_removed(self):
        result = analyze_unified_issues({
            "violations": [{"id": "image-alt", "impact": "serious", "help": "Images need alt text", "description": "Missing alt", "tags": ["wcag111"], "nodes": []}],
            "custom_issues": [{"id": "custom-image-alt", "severity": "serious", "title": "Missing image alt", "details": "No alt", "element": "img"}],
        })
        self.assertEqual(result["total_issues"], 1)
        self.assertEqual(result["issues"][0]["source"], "axe-core")

    def test_score_is_bounded(self):
        result = calculate_accessibility_score(100, {"critical": 10, "serious": 5, "moderate": 2, "minor": 1})
        self.assertGreaterEqual(result["score"], 0)
        self.assertLessEqual(result["score"], 100)

    def test_ai_json_parser(self):
        parsed = _parse_json_response('{"problem_summary":"Missing label","corrected_html":"<label>Name</label>"}')
        self.assertEqual(parsed["problem_summary"], "Missing label")

    def test_database_user_isolation_and_comparison(self):
        with tempfile.TemporaryDirectory() as folder:
            temp_db = Path(folder) / "test.db"
            with patch.object(database, "DB_PATH", temp_db):
                database.create_table()
                user_a = database.register_user("User A", "a@example.test", "password123")
                user_b = database.register_user("User B", "b@example.test", "password123")
                self.assertTrue(user_a["success"])
                self.assertTrue(user_b["success"])
                a = database.verify_user("a@example.test", "password123")
                b = database.verify_user("b@example.test", "password123")
                database.save_scan("https://example.com", 5, 80, user_id=a["id"])
                database.save_scan("https://example.com", 2, 92, user_id=a["id"])
                database.save_scan("https://example.com", 8, 60, user_id=b["id"])
                self.assertEqual(len(database.get_scan_history(user_id=a["id"])), 2)
                self.assertEqual(len(database.get_scan_history(user_id=b["id"])), 1)
                comparison = database.get_scan_comparison("https://example.com", user_id=a["id"])
                self.assertTrue(comparison["success"])
                self.assertEqual(comparison["score_difference"], 12)

    def test_pdf_generation(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.pdf"
            generate_pdf_report({
                "url": "https://example.com", "score": 90, "status": "Excellent",
                "total_issues": 1, "severity_summary": {"moderate": 1},
                "axe_violations": 1, "custom_issues": 0,
                "passed_checks": 20, "incomplete_checks": 1,
                "issues": [{
                    "id": "image-alt", "title": "Images need alt text",
                    "description": "An image is missing alternative text.",
                    "severity": "moderate", "wcag_reference": ["1.1.1"],
                    "wcag_level": "A", "wcag_confidence": "high",
                    "source": "axe-core", "elements": [{"html": "<img src='a.png'>", "target": ["img"]}]
                }],
                "ai_explanations": [{"issue_id": "image-alt", "ai_explanation": "### Problem summary\nAdd alternative text."}],
                "ai_fixes": [{"issue_id": "image-alt", "suggested_fix": "### Suggested fix\nAdd alt text.", "incorrect_html": "<img src='a.png'>", "corrected_html": "<img src='a.png' alt='Description'>"}]
            }, output)
            self.assertTrue(output.exists())
            self.assertTrue(output.read_bytes().startswith(b"%PDF"))

    def test_url_validator_rejects_localhost(self):
        self.assertFalse(is_safe_url("http://localhost:5000"))
        self.assertFalse(is_safe_url("file:///etc/passwd"))


if __name__ == "__main__":
    unittest.main()
