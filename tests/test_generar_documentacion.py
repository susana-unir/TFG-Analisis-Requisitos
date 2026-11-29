import json

from generar_documentacion import generar_texto, generar_archivo


def ejemplo(arquitectura="agente_unico"):
    return {
        "caso": "caso_prueba_04",
        "arquitectura": arquitectura,
        "modelo": "llama3.2:3b",
        "run": 6,
        "resultado": {
            "requisitos": [
                {"id": "R1", "texto": "El usuario podrá recuperar su contraseña.", "tipo": "funcional", "categoria_no_funcional": None, "problemas": []},
                {"id": "R2", "texto": "La búsqueda tardará menos de dos segundos.", "tipo": "no funcional", "categoria_no_funcional": "rendimiento", "problemas": [{"tipo": "ambigüedad", "descripcion": "Descripción de prueba"}]},
            ],
            "problemas_entre_requisitos": [],
        },
    }


def test_secciones_y_requisitos():
    doc = generar_texto(ejemplo())
    assert "## 2. Requisitos funcionales" in doc
    assert "## 3. Requisitos no funcionales" in doc
    assert "El usuario podrá recuperar su contraseña." in doc
    assert "**Categoría:** rendimiento" in doc
    assert "**R2 — ambigüedad:** Descripción de prueba" in doc


def test_no_inventa_relaciones():
    doc = generar_texto(ejemplo())
    assert "No se notificaron contradicciones ni duplicidades." in doc


def test_relaciones_se_muestran_sin_verificarlas():
    datos = ejemplo("multiagente")
    datos["resultado"]["problemas_entre_requisitos"] = [{
        "tipo": "duplicidad", "requisitos": ["R1", "R2"], "descripcion": "Relación propuesta por el modelo"
    }]
    doc = generar_texto(datos)
    assert "Duplicidad (R1, R2)" in doc
    assert "Relación propuesta por el modelo" in doc


def test_archivo_y_ambas_arquitecturas(tmp_path):
    for arq in ("agente_unico", "multiagente"):
        origen = tmp_path / f"caso_prueba_04_{arq}_run_06.json"
        origen.write_text(json.dumps(ejemplo(arq), ensure_ascii=False), encoding="utf-8")
        destino = generar_archivo(origen, tmp_path / "documentacion")
        assert destino.exists()
        assert f"**Arquitectura:** {arq.replace(chr(95), chr(92) + chr(95))}" in destino.read_text(encoding="utf-8")


def test_estructura_invalida():
    try:
        generar_texto({"resultado": {"requisitos": "incorrecto"}})
    except ValueError as error:
        assert "lista" in str(error)
    else:
        raise AssertionError("Debe rechazarse una estructura incorrecta")
