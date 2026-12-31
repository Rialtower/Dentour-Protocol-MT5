import unittest
from datetime import date, datetime, timezone

from ingest import rango_dia_cot_en_utc


class TestIngest(unittest.TestCase):
    def test_rango_dia_cot_se_convierte_a_utc(self) -> None:
        inicio, fin = rango_dia_cot_en_utc(date(2026, 8, 27))

        self.assertEqual(
            inicio,
            datetime(
                2026,
                8,
                27,
                5,
                0,
                tzinfo=timezone.utc,
            ),
        )

        self.assertEqual(
            fin,
            datetime(
                2026,
                8,
                28,
                5,
                0,
                tzinfo=timezone.utc,
            ),
        )

        self.assertGreater(fin, inicio)

    def test_rango_dura_exactamente_24_horas(self) -> None:
        inicio, fin = rango_dia_cot_en_utc(date(2026, 8, 27))

        self.assertEqual((fin - inicio).total_seconds(), 86400)

    def test_rango_devuelve_fechas_utc(self) -> None:
        inicio, fin = rango_dia_cot_en_utc(date(2026, 8, 27))

        self.assertEqual(inicio.tzinfo, timezone.utc)
        self.assertEqual(fin.tzinfo, timezone.utc)

    def test_rango_dia_cot_rechaza_fecha_futura(self) -> None:
        with self.assertRaisesRegex(ValueError, "fecha futura"):
            rango_dia_cot_en_utc(date(2999, 1, 1))