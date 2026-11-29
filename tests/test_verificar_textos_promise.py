from pathlib import Path
from verificar_textos_promise import leer_entrada, extraer_requisitos_resultado, comprobar


def test_leer_entrada(tmp_path):
    ruta = tmp_path / "lote.txt"
    ruta.write_text("R1: The system shall work.\nR2: The app shall open.\n", encoding="utf-8")
    assert leer_entrada(ruta) == {"R1": "The system shall work.", "R2": "The app shall open."}


def test_detecta_traduccion_y_faltantes():
    esperado = {"R1": "The system shall work.", "R2": "The app shall open."}
    salida = [{"id": "R1", "texto": "El sistema debe funcionar."}]
    r = comprobar(esperado, salida)
    assert r["modificados"] == ["R1"]
    assert r["faltantes"] == ["R2"]
    assert not r["correcto"]


def test_acepta_ambas_arquitecturas():
    requisitos = [{"id": "R1", "texto": "The system shall work."}]
    for datos in ({"requisitos": requisitos}, {"resultado": {"requisitos": requisitos}}):
        assert comprobar({"R1": "The system shall work."}, extraer_requisitos_resultado(datos))["correcto"]


def test_detecta_duplicados():
    esperado = {"R1": "A"}
    salida = [{"id": "R1", "texto": "A"}, {"id": "R1", "texto": "A"}]
    assert comprobar(esperado, salida)["duplicados"] == ["R1"]
