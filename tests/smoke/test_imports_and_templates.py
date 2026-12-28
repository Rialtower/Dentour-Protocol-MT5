from __future__ import annotations

import importlib
import unittest
from pathlib import Path


MODULES = (
    "sessions",
    "warroom",
    "news",
    "glossary",
    "datalake_status",
    "app",
)


class ImportAndTemplateTests(unittest.TestCase):
    def test_modules_import_without_error(self) -> None:
        for module_name in MODULES:
            with self.subTest(module=module_name):
                importlib.import_module(module_name)

    def test_static_favicon_exists(self) -> None:
        path = Path(__file__).resolve().parents[2] / "static" / "favicon.ico"
        self.assertTrue(path.is_file(), f"No existe el recurso estático: {path}")
        self.assertGreater(path.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
