"""Unit tests for Python Developer Toolkit."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from toolkit.cli import main
from toolkit.csv_analyzer import (
    analyze_csv,
    format_report,
    format_report_json,
    format_report_markdown,
)
from toolkit.json_tool import format_json, parse_json
from toolkit.organizer import DEFAULT_MANIFEST_NAME, classify_file, organize_directory, undo_organization
from toolkit.password import (
    AMBIGUOUS_CHARS,
    SYMBOLS,
    estimate_entropy_bits,
    generate_passphrase,
    generate_password,
    passphrase_entropy_bits,
    password_strength,
    strength_label,
)
from toolkit.qr import render_ascii, save_qr
from toolkit.units import convert_unit, list_units


class TestPasswordGenerator(unittest.TestCase):
    def test_default_length_and_classes(self) -> None:
        pw = generate_password()
        self.assertEqual(len(pw), 16)
        self.assertTrue(any(c.isupper() for c in pw))
        self.assertTrue(any(c.islower() for c in pw))
        self.assertTrue(any(c.isdigit() for c in pw))
        self.assertTrue(any(c in SYMBOLS for c in pw))

    def test_exclude_ambiguous(self) -> None:
        pw = generate_password(64, exclude_ambiguous=True)
        self.assertTrue(all(c not in AMBIGUOUS_CHARS for c in pw))

    def test_invalid_options(self) -> None:
        with self.assertRaises(ValueError):
            generate_password(3)
        with self.assertRaises(ValueError):
            generate_password(
                8, use_upper=False, use_lower=False, use_digits=False, use_symbols=False
            )

    def test_passphrase_and_strength(self) -> None:
        phrase = generate_passphrase(5, separator="_", capitalize=True, include_number=True)
        parts = phrase.split("_")
        self.assertEqual(len(parts), 6)
        self.assertTrue(parts[-1].isdigit())
        self.assertTrue(all(p[0].isupper() for p in parts[:-1]))
        with self.assertRaises(ValueError):
            generate_passphrase(2)

        weak_label, weak_bits = password_strength("abc")
        self.assertEqual(weak_label, "weak")
        self.assertGreater(weak_bits, 0.0)
        strong_pw = generate_password(20)
        strong_label, strong_bits = password_strength(strong_pw)
        self.assertIn(strong_label, {"strong", "very strong"})
        self.assertAlmostEqual(strong_bits, estimate_entropy_bits(strong_pw))
        phrase_bits = passphrase_entropy_bits(5, include_number=True)
        self.assertAlmostEqual(phrase_bits, 41.49, places=2)
        self.assertEqual(strength_label(phrase_bits), "fair")


class TestQrGenerator(unittest.TestCase):
    def test_render_ascii(self) -> None:
        art = render_ascii("https://github.com/Vikramg077")
        self.assertTrue(art.strip())

    def test_save_svg(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sample.svg"
            saved = save_qr("hello toolkit", out)
            self.assertEqual(saved, out)
            self.assertIn("<svg", out.read_text(encoding="utf-8"))

    def test_empty_data_and_bad_extension(self) -> None:
        with self.assertRaises(ValueError):
            render_ascii("")
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                save_qr("hello", Path(tmp) / "bad.txt")


class TestJsonTool(unittest.TestCase):
    def test_pretty_sort_and_compact(self) -> None:
        raw = '{"b": 1, "a": [2, 3]}'
        pretty = format_json(raw, indent=2, sort_keys=True)
        self.assertIn('\n  "a": [\n', pretty)
        self.assertLess(pretty.index('"a"'), pretty.index('"b"'))
        self.assertEqual(format_json(raw, sort_keys=True, compact=True), '{"a":[2,3],"b":1}')

    def test_invalid_json_reports_location(self) -> None:
        with self.assertRaisesRegex(ValueError, "line 1"):
            parse_json("{bad}")


class TestUnitConverter(unittest.TestCase):
    def test_length_weight_and_temperature(self) -> None:
        self.assertAlmostEqual(convert_unit(1, "km", "m"), 1000.0)
        self.assertAlmostEqual(convert_unit(1, "mi", "km"), 1.609344)
        self.assertAlmostEqual(convert_unit(1, "kg", "lb"), 2.20462262, places=5)
        self.assertAlmostEqual(convert_unit(100, "c", "f"), 212.0)
        self.assertAlmostEqual(convert_unit(32, "f", "c"), 0.0)
        self.assertAlmostEqual(convert_unit(0, "c", "k"), 273.15)

    def test_data_speed_and_time(self) -> None:
        # Data uses SI decimal prefixes: 1 gb = 1000 mb = 10**9 b.
        self.assertAlmostEqual(convert_unit(1, "gb", "mb"), 1000.0)
        self.assertAlmostEqual(convert_unit(2.5, "tb", "gb"), 2500.0)
        self.assertAlmostEqual(convert_unit(1500, "kb", "mb"), 1.5)
        self.assertAlmostEqual(convert_unit(36, "km/h", "m/s"), 10.0)
        self.assertAlmostEqual(convert_unit(60, "mph", "km/h"), 96.56064, places=5)
        self.assertAlmostEqual(convert_unit(1, "kn", "km/h"), 1.852)
        self.assertAlmostEqual(convert_unit(2, "h", "min"), 120.0)
        self.assertAlmostEqual(convert_unit(1, "d", "h"), 24.0)
        self.assertAlmostEqual(convert_unit(90, "s", "min"), 1.5)
        units = list_units()
        for category in ("data", "speed", "time"):
            self.assertIn(category, units)

    def test_incompatible_and_below_absolute_zero(self) -> None:
        with self.assertRaises(ValueError):
            convert_unit(1, "kg", "m")
        with self.assertRaises(ValueError):
            convert_unit(-10, "k", "c")
        with self.assertRaises(ValueError):
            convert_unit(1, "kg", "c")
        with self.assertRaises(ValueError):
            convert_unit(1, "gb", "m")
        with self.assertRaises(ValueError):
            convert_unit(1, "mph", "h")
        self.assertIn("temperature", list_units())


class TestFileOrganizer(unittest.TestCase):
    def test_classify_file(self) -> None:
        self.assertEqual(classify_file(Path("photo.PNG")), "Images")
        self.assertEqual(classify_file(Path("script.py")), "Code")
        self.assertEqual(classify_file(Path("mystery.xyz")), "Other")

    def test_dry_run_and_apply_with_collision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "photo.png").write_bytes(b"new")
            (root / "notes.md").write_text("hi", encoding="utf-8")
            (root / ".hidden").write_text("skip", encoding="utf-8")
            existing_dir = root / "Images"
            existing_dir.mkdir()
            (existing_dir / "photo.png").write_bytes(b"old")

            plan = organize_directory(root, apply=False)
            self.assertEqual(len(plan), 2)
            # Dry-run leaves source files untouched.
            self.assertTrue((root / "photo.png").exists())
            self.assertTrue((root / "notes.md").exists())

            organize_directory(root, apply=True)
            self.assertFalse((root / "photo.png").exists())
            self.assertEqual((root / "Images" / "photo.png").read_bytes(), b"old")
            self.assertEqual((root / "Images" / "photo (1).png").read_bytes(), b"new")
            self.assertTrue((root / "Documents" / "notes.md").exists())
            self.assertTrue((root / ".hidden").exists())
            manifest = root / DEFAULT_MANIFEST_NAME
            self.assertTrue(manifest.exists())

            restored = undo_organization(manifest)
            self.assertEqual(len(restored), 2)
            self.assertEqual((root / "photo.png").read_bytes(), b"new")
            self.assertTrue((root / "notes.md").exists())
            self.assertEqual((root / "Images" / "photo.png").read_bytes(), b"old")
            self.assertFalse((root / "Documents").exists())

    def test_undo_refuses_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "notes.md").write_text("original", encoding="utf-8")
            organize_directory(root, apply=True)
            (root / "notes.md").write_text("replacement", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                undo_organization(root / DEFAULT_MANIFEST_NAME)


class TestCsvAnalyzer(unittest.TestCase):
    def test_analyze_and_format_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "data.csv"
            csv_path.write_text(
                "name,team,score\nAsha,Eng,90\nVikram,Eng,80\nMeera,Design,\n",
                encoding="utf-8",
            )
            report = analyze_csv(csv_path)
            self.assertEqual(report.row_count, 3)
            by_name = {col.name: col for col in report.columns}
            self.assertFalse(by_name["team"].is_numeric)
            self.assertEqual(by_name["team"].top_value, "Eng")
            self.assertTrue(by_name["score"].is_numeric)
            self.assertEqual(by_name["score"].missing, 1)
            self.assertAlmostEqual(by_name["score"].mean or 0.0, 85.0)
            text = format_report(report)
            self.assertIn("mean=85.00", text)

    def test_filter_and_export_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "data.csv"
            csv_path.write_text(
                "name,team,score\nAsha,Eng,90\nVikram,Eng,80\nMeera,Design,95\n",
                encoding="utf-8",
            )
            filtered = analyze_csv(csv_path, where=["team=Eng", "name~=sha"])
            self.assertEqual(filtered.row_count, 1)
            self.assertAlmostEqual(filtered.columns[2].mean or 0.0, 90.0)

            json_out = format_report_json(filtered)
            self.assertIn('"row_count": 1', json_out)
            md_out = format_report_markdown(filtered)
            self.assertIn("| score | numeric |", md_out)

            excluded = analyze_csv(csv_path, where=["team!=Eng"])
            self.assertEqual(excluded.row_count, 1)

    def test_invalid_filter_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "data.csv"
            csv_path.write_text("name,score\nAsha,90\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                analyze_csv(csv_path, where=["missing_operator"])
            with self.assertRaises(ValueError):
                analyze_csv(csv_path, where=["unknown=1"])


class TestCli(unittest.TestCase):
    def test_cli_smoke(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["convert", "0", "c", "f"]), 0)
        self.assertIn("32 f", out.getvalue())

        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(main(["convert", "1", "kg", "km"]), 1)
        self.assertIn("Error:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
