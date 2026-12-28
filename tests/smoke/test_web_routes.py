from __future__ import annotations

import unittest

from fastapi.testclient import TestClient
from app import app


class WebRouteSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.client = TestClient(app, raise_server_exceptions=True)

    def test_dashboard_returns_html(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers.get("content-type", ""))

    def test_news_redirect_and_module_routes(self) -> None:
        redirect = self.client.get("/news/", follow_redirects=False)
        self.assertEqual(redirect.status_code, 307)
        self.assertEqual(redirect.headers.get("location"), "/novedades/")

        for route in ("/war-room/", "/novedades/", "/datalake/", "/glossary/"):
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertEqual(response.status_code, 200)
                self.assertIn("text/html", response.headers.get("content-type", ""))

    def test_openapi_schema_contains_active_routes(self) -> None:
        response = self.client.get("/openapi.json")
        self.assertEqual(response.status_code, 200)
        paths = response.json()["paths"]
        for expected in ("/war-room/", "/novedades/", "/datalake/", "/glossary/"):
            with self.subTest(path=expected):
                self.assertIn(expected, paths)
        self.assertNotIn("/research/", paths)
        self.assertNotIn("/research/analyze", paths)


if __name__ == "__main__":
    unittest.main()
