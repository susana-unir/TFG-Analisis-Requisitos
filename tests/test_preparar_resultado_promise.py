"""Pruebas sencillas para la preparación de resultados PROMISE."""

import copy
import pytest
from preparar_resultado_promise import preparar_resultado


def test_agente_unico_conserva_etiquetas_y_texto_original():
    # El agente ha quitado un signo; Python recupera el original.
    entrada = {"R1": "Example. :  More text"}
    datos = {"requisitos": [{"id": "R1", "texto": "Example. More text", "tipo": "funcional"}]}
    sin_modificar = copy.deepcopy(datos)

    preparado = preparar_resultado(entrada, datos)

    assert preparado["requisitos"][0]["texto"] == entrada["R1"]
    assert preparado["requisitos"][0]["tipo"] == "funcional"
    assert preparado["control_textos_promise"]["detalle_cambios"][0]["tipo_cambio"] == "contenido_o_puntuacion"
    assert datos == sin_modificar  # La salida original sigue intacta.


def test_multiagente_y_espacios():
    # Reconocer espacios duplicados como diferencias de formato.
    entrada = {"R1": "The  system works"}
    datos = {"resultado": {"requisitos": [{"id": "R1", "texto": "The system works", "tipo": "no funcional", "categoria_no_funcional": "usabilidad"}]}}

    preparado = preparar_resultado(entrada, datos)

    assert preparado["resultado"]["requisitos"][0]["texto"] == entrada["R1"]
    assert preparado["control_textos_promise"]["detalle_cambios"][0]["tipo_cambio"] == "solo_espacios"


def test_no_inventa_requisitos_faltantes():
    # Si el modelo omite un requisito, se informa del error.
    with pytest.raises(ValueError, match="Faltan requisitos"):
        preparar_resultado({"R1": "Uno", "R2": "Dos"}, {"requisitos": [{"id": "R1", "texto": "Uno"}]})


def test_no_acepta_identificadores_repetidos():
    # Un mismo identificador no puede aparecer dos veces.
    with pytest.raises(ValueError, match="repetido"):
        preparar_resultado({"R1": "Uno"}, {"requisitos": [{"id": "R1", "texto": "Uno"}, {"id": "R1", "texto": "Uno"}]})
