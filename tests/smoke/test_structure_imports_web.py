"""Pruebas de humo de estructura, imports, recursos estáticos y FastAPI."""

from __future__ import annotations

# Importación dinámica para comprobar módulos sin duplicar sentencias import.
import importlib
import unittest

# TestClient ejecuta rutas ASGI sin iniciar un servidor Uvicorn real.
from fastapi.testclient import TestClient

from app import app
from tests.helpers import project_root, required_project_files


MODULES = (
    "sessions",
    "warroom",
    "news",
    "glossary",
    "datalake_status",
    "app",
)


class StructureImportAndWebTests(unittest.TestCase):
    """Detecta rápidamente archivos ausentes, imports rotos y rutas 500."""

    @classmethod
    def setUpClass(cls) -> None:
        """Crea un cliente local y propaga excepciones del backend."""

        cls.client = TestClient(
            app,
            raise_server_exceptions=True,
        )

    def test_required_files_exist(self) -> None:
        """Informa todos los archivos faltantes en un único fallo."""

        root = project_root()
        missing = [
            relative_path
            for relative_path in required_project_files()
            if not (root / relative_path).is_file()
        ]

        self.assertFalse(
            missing,
            "Archivos requeridos ausentes:\n- "
            + "\n- ".join(missing),
        )

    def test_modules_import_without_error(self) -> None:
        """Cada módulo principal debe poder importarse en el entorno virtual."""

        for module_name in MODULES:
            with self.subTest(module=module_name):
                importlib.import_module(module_name)

    def test_static_favicon_exists(self) -> None:
        """Verifica que el recurso estático principal esté disponible."""

        path = project_root() / "static" / "favicon.ico"
        self.assertTrue(
            path.is_file(),
            f"No existe el recurso estático: {path}",
        )
        self.assertGreater(path.stat().st_size, 0)

    def test_dashboard_returns_html(self) -> None:
        """La ruta principal debe responder HTML 200 con enlaces a los módulos."""

        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "text/html",
            response.headers.get("content-type", ""),
        )
        for href in ("/war-room/", "/news/", "/datalake/", "/glossary/"):
            with self.subTest(href=href):
                self.assertIn(f'href="{href}"', response.text)
        self.assertNotIn('href="/research/"', response.text)

    def test_static_theme_assets_served(self) -> None:
        """Verifica que los activos del tema compartido respondan HTTP 200."""

        for asset, expected_type in (
            ("/static/theme.css", "text/css"),
            ("/static/theme.js", "javascript"),
        ):
            with self.subTest(asset=asset):
                response = self.client.get(asset)
                self.assertEqual(response.status_code, 200)
                self.assertIn(expected_type, response.headers.get("content-type", ""))

    def test_module_pages_return_html(self) -> None:
        """Los routers independientes deben responder HTML 200 directamente con el tema."""

        for route in ("/", "/war-room/", "/news/", "/datalake/", "/glossary/"):
            with self.subTest(route=route):
                response = self.client.get(route, follow_redirects=False)
                self.assertEqual(response.status_code, 200)
                self.assertIn(
                    "text/html",
                    response.headers.get("content-type", ""),
                )
                self.assertIn("/static/theme.css", response.text)
                self.assertIn("/static/theme.js", response.text)
                self.assertIn("data-theme-toggle", response.text)

    def test_openapi_contains_active_routes(self) -> None:
        """Los routers activos deben quedar registrados dentro de app.py."""

        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)

        paths = response.json()["paths"]
        for expected in ("/", "/analizar", "/resultado", "/war-room/", "/news/", "/datalake/", "/glossary/"):
            with self.subTest(path=expected):
                self.assertIn(expected, paths)
        self.assertNotIn("/novedades/", paths)
        self.assertNotIn("/research/", paths)
        self.assertNotIn("/research/analyze", paths)


if __name__ == "__main__":
    unittest.main()
