from datetime import date as Fecha, datetime, timezone
from unittest.mock import patch
from cazador.motor import _cerrada


class FechaLocal(Fecha):
    @classmethod
    def today(cls):
        return Fecha(2026,11,24)


def test_cierre_hoy_no_vence_antes_de_medianoche_local():
    # Son las 20:00 en Perú, pero UTC ya es el día siguiente.
    with patch('cazador.motor.date', FechaLocal), patch('cazador.motor.datetime') as reloj:
        reloj.strptime.side_effect=datetime.strptime
        reloj.now.return_value=datetime(2026,11,25,1,0,tzinfo=timezone.utc)
        assert not _cerrada('2026-11-24')
        assert _cerrada('2026-11-23')
