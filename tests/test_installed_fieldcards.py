"""Tests for the installed replay's import origin guard."""

import tempfile
import unittest
from pathlib import Path

from check_installed_fieldcards import check_origin


class InstalledOriginTests(unittest.TestCase):
    def test_accepts_only_installation_outside_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root / "repo"
            site = root / "venv" / "site-packages"
            installed = site / "vlm_eval" / "__init__.py"
            for package in (source / "src/vlm_eval", installed.parent):
                package.mkdir(parents=True)
                (package / "__init__.py").touch()
            check_origin(installed, [site], source)
            for origin in (source / "src/vlm_eval/__init__.py", root / "other/__init__.py"):
                with self.subTest(origin=origin), self.assertRaises(ValueError):
                    check_origin(origin, [site], source)

    def test_requires_matching_python_paths_and_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            source = root / "repo"
            site = root / "site-packages"
            installed = site / "vlm_eval"
            for package in (source / "src/vlm_eval", installed):
                (package / "nested").mkdir(parents=True)
                (package / "__init__.py").touch()
                (package / "nested/code.py").write_bytes(b"x = 1\n")
            origin = installed / "__init__.py"
            check_origin(origin, [site], source)
            code = installed / "nested/code.py"
            code.write_bytes(b"x = 2\n")
            with self.assertRaisesRegex(ValueError, "nested/code.py"):
                check_origin(origin, [site], source)
            code.unlink()
            with self.assertRaisesRegex(ValueError, "nested/code.py"):
                check_origin(origin, [site], source)
            code.write_bytes(b"x = 1\n")
            (installed / "extra.py").touch()
            with self.assertRaisesRegex(ValueError, "extra.py"):
                check_origin(origin, [site], source)

    def test_rejects_source_even_when_inside_a_site_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp).resolve() / "repo"
            site = source / ".venv/site-packages"
            with self.assertRaises(ValueError):
                check_origin(site / "vlm_eval/__init__.py", [site], source)
