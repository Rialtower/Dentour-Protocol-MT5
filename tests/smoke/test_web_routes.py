from __future__ import annotations

import unittest

from fastapi.testclient import TestClient
from app import app


class WebRouteSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app, raise_server_exceptions=True)

    def test_welcome_route_returns_200(self) -> None:
        response = self.client.get("/welcome", follow_redirects=False)
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers.get("content-type", ""))
        self.assertIn("Dentour Protocol MT5 v5.11", response.text)

    def test_dashboard_returns_html(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers.get("content-type", ""))

    def test_module_routes_return_200_directly(self) -> None:
        for route in ("/war-room/", "/news/", "/datalake/", "/glossary/"):
            with self.subTest(route=route):
                response = self.client.get(route, follow_redirects=False)
                self.assertEqual(response.status_code, 200)
                self.assertIn("text/html", response.headers.get("content-type", ""))

    def test_openapi_schema_contains_active_routes(self) -> None:
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        paths = response.json()["paths"]
        for expected in ("/war-room/", "/news/", "/datalake/", "/glossary/"):
            with self.subTest(path=expected):
                self.assertIn(expected, paths)
        self.assertNotIn("/novedades/", paths)
        self.assertNotIn("/research/", paths)
        self.assertNotIn("/research/analyze", paths)


if __name__ == "__main__":
    unittest.main()
