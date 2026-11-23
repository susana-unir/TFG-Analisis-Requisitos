from utilidades import (
    limpiar_markdown,
    normalizar_resultado,
    siguiente_archivo_resultado,
    calcular_resumen_tiempos,
)


def test_normalizar_requisito_completo():
    datos = {
        "requisitos": [
            {
                "id": "R1",
                "texto": "El usuario podrá iniciar sesión",
                "tipo": "funcional",
                "categoria_no_funcional": None,
                "problemas": []
            }
        ],
        "problemas_entre_requisitos": []
    }

    resultado = normalizar_resultado(datos)

    assert resultado["requisitos"][0]["id"] == "R1"
    assert resultado["requisitos"][0]["texto"] == "El usuario podrá iniciar sesión"
    assert resultado["requisitos"][0]["tipo"] == "funcional"
    assert resultado["requisitos"][0]["categoria_no_funcional"] is None
    assert resultado["requisitos"][0]["problemas"] == []


def test_normalizar_campos_que_faltan():
    datos = {
        "requisitos": [
            {
                "id": "R1",
                "texto": "El sistema debe mostrar &quot;OK&quot;",
                "tipo": "funcional"
            }
        ]
    }

    resultado = normalizar_resultado(datos)
    requisito = resultado["requisitos"][0]

    assert requisito["id"] == "R1"
    assert requisito["texto"] == 'El sistema debe mostrar "OK"'
    assert requisito["tipo"] == "funcional"
    assert requisito["categoria_no_funcional"] is None
    assert requisito["problemas"] == []
    assert resultado["problemas_entre_requisitos"] == []


def test_problemas_deben_ser_lista():
    datos = {
        "requisitos": [
            {
                "id": "R1",
                "texto": "Texto",
                "tipo": "funcional",
                "problemas": "valor incorrecto"
            }
        ]
    }

    resultado = normalizar_resultado(datos)

    assert resultado["requisitos"][0]["problemas"] == []


def test_normalizar_problemas_entre_requisitos():
    datos = {
        "requisitos": [],
        "problemas_entre_requisitos": [
            {
                "tipo": "contradicción",
                "requisitos": ["R1", "R2"],
                "descripcion": "Acceso &quot;incompatible&quot;"
            },
            {
                "tipo": "duplicidad"
            }
        ]
    }

    resultado = normalizar_resultado(datos)
    problemas = resultado["problemas_entre_requisitos"]

    assert problemas[0]["descripcion"] == 'Acceso "incompatible"'
    assert problemas[1]["requisitos"] == []
    assert problemas[1]["descripcion"] == ""


def test_siguiente_archivo_resultado(tmp_path):
    (tmp_path / "caso_prueba_01_agente_unico_run_01.json").write_text(
        "{}", encoding="utf-8"
    )
    (tmp_path / "caso_prueba_01_agente_unico_run_02.json").write_text(
        "{}", encoding="utf-8"
    )

    numero_run, nombre = siguiente_archivo_resultado(
        "caso_prueba_01",
        carpeta=tmp_path
    )

    assert numero_run == 3
    assert nombre.name == "caso_prueba_01_agente_unico_run_03.json"


def test_calcular_resumen_tiempos():
    resultado = calcular_resumen_tiempos([10.0, 20.0, 30.0])

    assert resultado["media"] == 20.0
    assert resultado["minimo"] == 10.0
    assert resultado["maximo"] == 30.0
