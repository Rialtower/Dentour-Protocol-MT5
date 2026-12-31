import unittest

from fastapi import FastAPI

import app as app_module


class TestApp(unittest.TestCase):
    def test_app_es_instancia_fastapi(self) -> None:
        self.assertIsInstance(app_module.app, FastAPI)