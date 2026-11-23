from typing import TypedDict
from langgraph.graph import StateGraph, START, END
import requests
import json
import html
import time
from pathlib import Path

URL_OLLAMA = "http://localhost:11434/api/generate"
MODELO = "llama3.2:3b"
TEMPERATURA = 0.2


# --------------------------------------------------
# Esquemas JSON para salidas estructuradas de Ollama
# --------------------------------------------------

ESQUEMA_EXTRACCION = {
    "type": "object",
    "properties": {
        "requisitos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "texto": {"type": "string"}
                },
                "required": ["id", "texto"]
            }
        }
    },
    "required": ["requisitos"]
}

ESQUEMA_CLASIFICACION = {
    "type": "object",
    "properties": {
        "requisitos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "texto": {"type": "string"},
                    "tipo": {
                        "type": "string",
                        "enum": ["funcional", "no funcional"]
                    },
                    "categoria_no_funcional": {
                        "type": ["string", "null"]
                    }
                },
                "required": [
                    "id",
                    "texto",
                    "tipo",
                    "categoria_no_funcional"
                ]
            }
        }
    },
    "required": ["requisitos"]
}

ESQUEMA_REVISION_LOCAL = {
    "type": "object",
    "properties": {
        "problemas_locales": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "requisito": {"type": "string"},
                    "tipo": {
                        "type": "string",
                        "enum": ["ambigüedad", "incompleto"]
                    },
                    "descripcion": {"type": "string"}
                },
                "required": [
                    "requisito",
                    "tipo",
                    "descripcion"
                ]
            }
        }
    },
    "required": ["problemas_locales"]
}

ESQUEMA_CONTRADICCIONES = {
    "type": "object",
    "properties": {
        "contradicciones": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {
                        "type": "string",
                        "enum": ["contradicción"]
                    },
                    "requisitos": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "descripcion": {"type": "string"}
                },
                "required": [
                    "tipo",
                    "requisitos",
                    "descripcion"
                ]
            }
        }
    },
    "required": ["contradicciones"]
}

ESQUEMA_DUPLICIDADES = {
    "type": "object",
    "properties": {
        "duplicidades": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {
                        "type": "string",
                        "enum": ["duplicidad"]
                    },
                    "requisitos": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "descripcion": {"type": "string"}
                },
                "required": [
                    "tipo",
                    "requisitos",
                    "descripcion"
                ]
            }
        }
    },
    "required": ["duplicidades"]
}

ESQUEMA_VERIFICACION_RELACION = {
    "type": "object",
    "properties": {
        "confirmada": {"type": "boolean"},
        "descripcion": {"type": "string"}
    },
    "required": [
        "confirmada",
        "descripcion"
    ]
}



# --------------------------------------------------
# 1. Estado compartido
# --------------------------------------------------

class EstadoMultiagente(TypedDict):
    texto_original: str
    requisitos_extraidos: list
    requisitos_clasificados: list
    problemas_locales: list
    contradicciones: list
    duplicidades: list
    problemas_entre_requisitos: list
    resultado_final: dict


# --------------------------------------------------
# 2. Agente de extracción
# --------------------------------------------------

def agente_extraccion(estado: EstadoMultiagente):

    print("Ejecutando agente de extracción...")

    prompt = f"""
Analiza el siguiente texto y extrae únicamente los requisitos software que contiene.

Tu única tarea es identificar y separar los requisitos.

No debes:
- clasificarlos como funcionales o no funcionales;
- detectar ambigüedades;
- detectar contradicciones;
- detectar duplicidades;
- añadir información que no aparezca en el texto.

Asigna identificadores consecutivos empezando por R1.

Devuelve únicamente JSON válido con esta estructura:

{{
  "requisitos": [
    {{
      "id": "R1",
      "texto": "<texto original del requisito>"
    }}
  ]
}}

Texto a analizar:

{estado["texto_original"]}
"""

    datos = {
        "model": MODELO,
        "prompt": prompt,
        "stream": False,
        "format": ESQUEMA_EXTRACCION,
        "options": {
            "temperature": TEMPERATURA
        }
    }

    respuesta = requests.post(
        URL_OLLAMA,
        json=datos,
        timeout=300
    )

    resultado = respuesta.json()
    texto_respuesta = resultado["response"].strip()

    print("\nRespuesta del agente de extracción:")
    print(texto_respuesta)

    # Limpiar la respuesta
    if "```json" in texto_respuesta:

        inicio = texto_respuesta.find("```json") + len("```json")

        fin = texto_respuesta.find(
            "```",
            inicio
        )

        if fin != -1:
            texto_respuesta = texto_respuesta[
                inicio:fin
            ].strip()

    else:

        inicio = texto_respuesta.find("{")
        fin = texto_respuesta.rfind("}")

        if inicio != -1 and fin != -1:
            texto_respuesta = texto_respuesta[
                inicio:fin + 1
            ].strip()

    try:
        datos_json = json.loads(texto_respuesta)

        requisitos = datos_json.get(
            "requisitos",
            []
        )

        print(
            f"Requisitos extraídos: {len(requisitos)}"
        )

        return {
            "requisitos_extraidos": requisitos
        }

    except json.JSONDecodeError:

        print(
            "Error: el agente de extracción "
            "no ha devuelto JSON válido."
        )

        return {
            "requisitos_extraidos": []
        }


# --------------------------------------------------
# 3. Agente de clasificación
# --------------------------------------------------

def agente_clasificacion(estado: EstadoMultiagente):

    print("Ejecutando agente de clasificación...")

    requisitos = estado["requisitos_extraidos"]

    if not requisitos:

        print(
            "No hay requisitos extraídos. "
            "Se omite la clasificación."
        )

        return {
            "requisitos_clasificados": []
        }

    prompt = f"""
Clasifica los siguientes requisitos software.

Tu única tarea es clasificar cada requisito como:

- "funcional": describe una acción, servicio o comportamiento que debe realizar el sistema.
- "no funcional": describe una propiedad, restricción o característica de calidad del sistema,
  por ejemplo rendimiento, seguridad, disponibilidad o usabilidad.

Si el requisito es no funcional, indica su categoría cuando sea posible.

No debes:
- modificar el texto original del requisito;
- añadir nuevos requisitos;
- detectar ambigüedades;
- detectar requisitos incompletos;
- detectar contradicciones;
- detectar duplicidades.

Devuelve únicamente JSON válido con esta estructura:

{{
  "requisitos": [
    {{
      "id": "R1",
      "texto": "<texto original>",
      "tipo": "<funcional o no funcional>",
      "categoria_no_funcional": "<categoria o null>"
    }}
  ]
}}

Requisitos a clasificar:

{json.dumps(requisitos, ensure_ascii=False)}
"""

    datos = {
        "model": MODELO,
        "prompt": prompt,
        "stream": False,
        "format": ESQUEMA_CLASIFICACION,
        "options": {
            "temperature": TEMPERATURA
        }
    }

    respuesta = requests.post(
        URL_OLLAMA,
        json=datos,
        timeout=300
    )

    resultado = respuesta.json()

    texto_respuesta = resultado[
        "response"
    ].strip()

    print(
        "\nRespuesta del agente de clasificación:"
    )

    print(
        texto_respuesta
    )

    # --------------------------------------------------
    # Buscar el primer objeto JSON de la respuesta
    # --------------------------------------------------

    inicio = texto_respuesta.find("{")

    if inicio == -1:

        print(
            "Error: no se ha encontrado JSON "
            "en la respuesta del agente de clasificación."
        )

        return {
            "requisitos_clasificados": []
        }

    fragmento = texto_respuesta[inicio:]

    # --------------------------------------------------
    # Extraer el primer JSON válido
    # --------------------------------------------------

    try:

        decoder = json.JSONDecoder()

        datos_json, _ = decoder.raw_decode(
            fragmento
        )

    except json.JSONDecodeError as error:

        print(
            "Error: el agente de clasificación "
            "no ha devuelto JSON válido."
        )

        print(
            f"Detalle del error: {error}"
        )

        return {
            "requisitos_clasificados": []
        }

    # --------------------------------------------------
    # Obtener requisitos clasificados
    # --------------------------------------------------

    requisitos_clasificados = datos_json.get(
        "requisitos",
        []
    )

    if not isinstance(
        requisitos_clasificados,
        list
    ):

        requisitos_clasificados = []

    # --------------------------------------------------
    # Normalizar requisitos clasificados
    # --------------------------------------------------

    for requisito in requisitos_clasificados:

        requisito["id"] = requisito.get(
            "id",
            ""
        )

        requisito["texto"] = requisito.get(
            "texto",
            ""
        )

        requisito["tipo"] = requisito.get(
            "tipo",
            ""
        )

        requisito[
            "categoria_no_funcional"
        ] = requisito.get(
            "categoria_no_funcional",
            None
        )

    print(
        f"Requisitos clasificados: "
        f"{len(requisitos_clasificados)}"
    )

    return {
        "requisitos_clasificados":
            requisitos_clasificados
    }

# --------------------------------------------------
# 4. Agente revisor local
# --------------------------------------------------

def agente_revision_local(estado: EstadoMultiagente):

    print("Ejecutando agente de revisión local...")

    requisitos = estado["requisitos_clasificados"]

    if not requisitos:
        print(
            "No hay requisitos clasificados. "
            "Se omite la revisión local."
        )

        return {
            "problemas_locales": []
        }

    prompt = f"""
Revisa los siguientes requisitos software.

Tu única tarea es detectar problemas locales en cada requisito.

Debes identificar únicamente:

- ambigüedad: una expresión vaga, no medible o que puede interpretarse de distintas formas;
- incompleto: falta información necesaria para comprender o verificar el requisito.

No debes:
- detectar contradicciones;
- detectar duplicidades;
- modificar los requisitos;
- cambiar su clasificación;
- añadir requisitos nuevos;
- añadir información que no aparezca en el texto original.

Expresiones como "rápidamente", "fácil de usar", "adecuado"
o "cuando sea necesario" deben considerarse ambiguas si no incluyen
un criterio que permita medirlas o verificarlas.

Antes de devolver la respuesta, comprueba que cada problema está
asociado al requisito correcto.

Antes de marcar un problema:

- Lee el requisito completo y comprueba si la información que consideras ausente
  ya aparece explícitamente en el texto.

- No marques un requisito como ambiguo simplemente porque podría contener más detalles.

- Solo existe ambigüedad cuando hay una expresión que admite varias interpretaciones
  razonables o cuando contiene términos vagos o no medibles.

- Si la acción, el actor y la información necesaria están claramente indicados,
  no marques el requisito como ambiguo.

- No inventes información ausente ni afirmes que falta un dato que ya aparece
  explícitamente en el requisito.

- Considera un requisito incompleto únicamente cuando falte información necesaria
  para comprender qué debe hacer el sistema o para poder verificar su cumplimiento.

Antes de devolver la respuesta, vuelve a leer el texto original de cada requisito
y comprueba que la descripción del problema sea compatible con lo que realmente dice.

Devuelve únicamente JSON válido con esta estructura:

{{
  "problemas_locales": [
    {{
      "requisito": "R1",
      "tipo": "<ambigüedad o incompleto>",
      "descripcion": "<descripcion del problema>"
    }}
  ]
}}

Si no existe ningún problema local, usa:

"problemas_locales": []

Requisitos a revisar:

{json.dumps(requisitos, ensure_ascii=False)}
"""

    datos = {
        "model": MODELO,
        "prompt": prompt,
        "stream": False,
        "format": ESQUEMA_REVISION_LOCAL,
        "options": {
            "temperature": TEMPERATURA
        }
    }

    respuesta = requests.post(
        URL_OLLAMA,
        json=datos,
        timeout=300
    )

    resultado = respuesta.json()
    texto_respuesta = resultado["response"].strip()

    print("\nRespuesta del agente de revisión local:")
    print(texto_respuesta)

    # Limpiar posibles bloques Markdown
    if "```json" in texto_respuesta:

        inicio = texto_respuesta.find("```json") + len("```json")

        fin = texto_respuesta.find(
            "```",
            inicio
        )

        if fin != -1:
            texto_respuesta = texto_respuesta[
                inicio:fin
            ].strip()

    else:

        inicio = texto_respuesta.find("{")
        fin = texto_respuesta.rfind("}")

        if inicio != -1 and fin != -1:
            texto_respuesta = texto_respuesta[
                inicio:fin + 1
            ].strip()

    try:
        datos_json = json.loads(texto_respuesta)

        problemas_locales = datos_json.get(
            "problemas_locales",
            []
        )

        for problema in problemas_locales:

            problema["requisito"] = problema.get(
                "requisito",
                ""
            )

            problema["tipo"] = problema.get(
                "tipo",
                ""
            )

            problema["descripcion"] = html.unescape(
                problema.get(
                    "descripcion",
                    ""
                )
            )        

        if not isinstance(problemas_locales, list):
            problemas_locales = []

        print(
            f"Problemas locales detectados: "
            f"{len(problemas_locales)}"
        )

        return {
            "problemas_locales": problemas_locales
        }

    except json.JSONDecodeError as error:

        print(
            "Error: el agente de revisión local "
            "no ha devuelto JSON válido."
        )

        print(f"Detalle del error: {error}")

        return {
            "problemas_locales": []
        }


# --------------------------------------------------
# 5. Agente de contradicciones
# --------------------------------------------------

def agente_contradicciones(estado: EstadoMultiagente):

    print("Ejecutando agente de contradicciones...")

    requisitos = estado.get(
        "requisitos_clasificados",
        []
    )

    if not requisitos:

        print(
            "No hay requisitos clasificados. "
            "Se omite el análisis de contradicciones."
        )

        return {
            "contradicciones": []
        }

    prompt = f"""
Analiza los siguientes requisitos software.

Tu única tarea es detectar CONTRADICCIONES entre requisitos.

Existe contradicción únicamente cuando dos requisitos contienen
condiciones incompatibles que no pueden cumplirse simultáneamente.

Reglas:

- Basa el análisis únicamente en el texto de los requisitos.
- No inventes consecuencias técnicas.
- No detectes duplicidades.
- No detectes ambigüedades.
- No detectes requisitos incompletos.
- Si dos requisitos pueden cumplirse simultáneamente, no existe contradicción.

Devuelve únicamente JSON con esta estructura:

{{
  "contradicciones": [
    {{
      "tipo": "contradicción",
      "requisitos": ["R1", "R2"],
      "descripcion": "<explicacion breve>"
    }}
  ]
}}

Si no existen contradicciones:

{{
  "contradicciones": []
}}

Requisitos:

{json.dumps(requisitos, ensure_ascii=False)}
"""

    datos = {
        "model": MODELO,
        "prompt": prompt,
        "stream": False,
        "format": ESQUEMA_CONTRADICCIONES,
        "options": {
            "temperature": TEMPERATURA
        }
    }

    respuesta = requests.post(
        URL_OLLAMA,
        json=datos,
        timeout=300
    )

    resultado = respuesta.json()

    texto_respuesta = resultado[
        "response"
    ].strip()

    print(
        "\nRespuesta del agente de contradicciones:"
    )

    print(
        texto_respuesta
    )

    # Buscar el primer JSON
    inicio = texto_respuesta.find("{")

    if inicio == -1:

        print(
            "No se ha encontrado JSON "
            "en la respuesta."
        )

        return {
            "contradicciones": []
        }

    fragmento = texto_respuesta[inicio:]

    try:

        decoder = json.JSONDecoder()

        datos_json, _ = decoder.raw_decode(
            fragmento
        )

    except json.JSONDecodeError as error:

        print(
            "Error al interpretar el JSON "
            "del agente de contradicciones."
        )

        print(
            f"Detalle: {error}"
        )

        return {
            "contradicciones": []
        }

    contradicciones = datos_json.get(
        "contradicciones",
        []
    )

    if not isinstance(
        contradicciones,
        list
    ):
        contradicciones = []

    contradicciones_validas = []

    for contradiccion in contradicciones:

        tipo = contradiccion.get(
            "tipo",
            ""
        ).strip().lower()

        if tipo == "contradicción":

            contradiccion["tipo"] = "contradicción"

            contradiccion["requisitos"] = (
                contradiccion.get(
                    "requisitos",
                    []
                )
            )

            contradiccion["descripcion"] = (
                html.unescape(
                    contradiccion.get(
                        "descripcion",
                        ""
                    )
                )
            )

            contradicciones_validas.append(
                contradiccion
            )

    print(
        f"Contradicciones detectadas: "
        f"{len(contradicciones_validas)}"
    )

    return {
        "contradicciones":
            contradicciones_validas
    }


# --------------------------------------------------
# 6. Agente de duplicidades
# --------------------------------------------------    

def agente_duplicidades(estado: EstadoMultiagente):

    print("Ejecutando agente de duplicidades...")

    requisitos = estado["requisitos_clasificados"]

    if not requisitos:
        print(
            "No hay requisitos clasificados. "
            "Se omite el análisis de duplicidades."
        )

        return {
            "duplicidades": []
        }

    prompt = f"""
Analiza los siguientes requisitos software.

Tu única tarea es detectar DUPLICIDADES entre requisitos.

Una duplicidad existe solamente cuando dos requisitos expresan
esencialmente la misma obligación o funcionalidad.

Para que dos requisitos sean duplicados deben cumplirse TODAS
estas condiciones:

1. La acción principal debe ser la misma.
2. El objeto sobre el que se realiza la acción debe ser el mismo.
3. La finalidad debe ser esencialmente la misma.
4. No deben existir condiciones incompatibles.

Si la acción principal es diferente, NO existe duplicidad.

Ejemplos conceptuales de acciones diferentes:

- iniciar sesión y bloquear una cuenta son acciones diferentes;
- consultar información y eliminar información son acciones diferentes;
- crear un usuario y modificar un usuario son acciones diferentes.

No consideres dos requisitos duplicados únicamente porque:
- pertenecen al mismo sistema;
- hablan de usuarios;
- pertenecen a la misma categoría;
- están relacionados funcionalmente.

Debes basarte exclusivamente en el texto proporcionado.

No inventes acciones, objetos o relaciones que no aparezcan
explícitamente en los requisitos.

IMPORTANTE:

Si durante tu análisis determinas que las acciones son diferentes,
el resultado DEBE ser:

{{
  "duplicidades": []
}}

No incluyas en el JSON una duplicidad si posteriormente concluyes
que los requisitos realizan acciones diferentes.

Devuelve solamente un objeto JSON.
No añadas explicaciones antes ni después del JSON.

Formato:

{{
  "duplicidades": [
    {{
      "tipo": "duplicidad",
      "requisitos": ["R1", "R2"],
      "descripcion": "<explicacion basada exclusivamente en el texto>"
    }}
  ]
}}

Si no existe ninguna duplicidad:

{{
  "duplicidades": []
}}

Requisitos a analizar:

{json.dumps(requisitos, ensure_ascii=False)}
"""
    datos = {
        "model": MODELO,
        "prompt": prompt,
        "stream": False,
        "format": ESQUEMA_DUPLICIDADES,
        "options": {
            "temperature": TEMPERATURA
        }
    }

    respuesta = requests.post(
        URL_OLLAMA,
        json=datos,
        timeout=300
    )

    resultado = respuesta.json()
    texto_respuesta = resultado["response"].strip()

    print("\nRespuesta del agente de duplicidades:")
    print(texto_respuesta)

    # Limpiar respuesta
    if "```json" in texto_respuesta:

        inicio = texto_respuesta.find("```json") + len("```json")

        fin = texto_respuesta.find(
            "```",
            inicio
        )

        if fin != -1:
            texto_respuesta = texto_respuesta[
                inicio:fin
            ].strip()

    else:

        inicio = texto_respuesta.find("{")
        fin = texto_respuesta.rfind("}")

        if inicio != -1 and fin != -1:
            texto_respuesta = texto_respuesta[
                inicio:fin + 1
            ].strip()

    try:
        datos_json = json.loads(texto_respuesta)

        duplicidades = datos_json.get(
            "duplicidades",
            []
        )

        if not isinstance(duplicidades, list):
            duplicidades = []

        duplicidades_validas = []

        for problema in duplicidades:

            tipo = problema.get(
                "tipo",
                ""
            ).strip().lower()

            if tipo == "duplicidad":

                problema["tipo"] = "duplicidad"

                problema["requisitos"] = problema.get(
                    "requisitos",
                    []
                )

                problema["descripcion"] = html.unescape(
                    problema.get(
                        "descripcion",
                        ""
                    )
                )

                duplicidades_validas.append(
                    problema
                )

        for problema in duplicidades:

            problema["tipo"] = problema.get(
                "tipo",
                "duplicidad"
            )

            problema["requisitos"] = problema.get(
                "requisitos",
                []
            )

            problema["descripcion"] = html.unescape(
                problema.get(
                    "descripcion",
                    ""
                )
            )

        print(
            f"Duplicidades detectadas: "
            f"{len(duplicidades_validas)}"
        )

        return {
            "duplicidades":
                duplicidades_validas
        }

    except json.JSONDecodeError as error:

        print(
            "Error: el agente de duplicidades "
            "no ha devuelto JSON válido."
        )

        print(f"Detalle del error: {error}")

        return {
            "duplicidades": []
        }


def agente_verificador_relaciones(estado: EstadoMultiagente):

    print("Ejecutando agente verificador de relaciones...")

    requisitos = estado.get(
        "requisitos_clasificados",
        []
    )

    contradicciones = estado.get(
        "contradicciones",
        []
    )

    duplicidades = estado.get(
        "duplicidades",
        []
    )

    relaciones_candidatas = (
        contradicciones + duplicidades
    )

    if not relaciones_candidatas:

        print(
            "No hay relaciones candidatas que verificar."
        )

        return {
            "problemas_entre_requisitos": []
        }

    relaciones_confirmadas = []

    for relacion in relaciones_candidatas:

        tipo = relacion.get(
            "tipo",
            ""
        )

        # ----------------------------------------
        # Prompt específico para contradicciones
        # ----------------------------------------

        if tipo == "contradicción":

            reglas = """
La relación candidata es una CONTRADICCIÓN.

Debes comprobar únicamente si existe contradicción.

Existe contradicción cuando cumplir un requisito impide cumplir
el otro requisito.

La ausencia de una condición o comportamiento en un requisito
no implica contradicción con otro requisito que sí lo especifique.

Dos requisitos pueden complementarse.

Que un requisito permita realizar una acción y otro añada
una acción adicional asociada no constituye una contradicción.

Por ejemplo:

- "todos los usuarios pueden acceder"
- "solo los administradores pueden acceder"

Estas condiciones sí son contradictorias.

No debes comprobar si los requisitos son duplicados.
Solo debes comprobar si las condiciones son realmente incompatibles.
"""

        # ----------------------------------------
        # Prompt específico para duplicidades
        # ----------------------------------------

        elif tipo == "duplicidad":

            reglas = """
La relación candidata es una DUPLICIDAD.

Debes comprobar únicamente si existe duplicidad.

Existe duplicidad cuando dos requisitos describen esencialmente
la misma acción, sobre el mismo objeto y con la misma finalidad.

Si existen restricciones incompatibles, no es una duplicidad.

Si las acciones son diferentes, no es una duplicidad.

No debes comprobar si existe contradicción.
"""

        else:

            continue

        prompt = f"""
Verifica la siguiente relación entre requisitos software.

Basa tu decisión únicamente en el texto de los requisitos.
No inventes información.
No busques nuevas relaciones.

{reglas}

Requisitos:

{json.dumps(requisitos, ensure_ascii=False)}

Relación candidata:

{json.dumps(relacion, ensure_ascii=False)}

Devuelve únicamente JSON:

{{
  "confirmada": true,
  "descripcion": "<explicacion breve>"
}}

o:

{{
  "confirmada": false,
  "descripcion": "<explicacion breve>"
}}
"""

        datos = {
            "model": MODELO,
            "prompt": prompt,
            "stream": False,
            "format": ESQUEMA_VERIFICACION_RELACION,
            "options": {
                "temperature": TEMPERATURA
            }
        }

        respuesta = requests.post(
            URL_OLLAMA,
            json=datos,
            timeout=300
        )

        resultado = respuesta.json()

        texto_respuesta = resultado[
            "response"
        ].strip()

        print(
            "\nRelación candidata:"
        )

        print(relacion)

        print(
            "Respuesta del verificador:"
        )

        print(texto_respuesta)

        # Buscar JSON
        inicio = texto_respuesta.find("{")

        if inicio == -1:
            continue

        fragmento = texto_respuesta[inicio:]

        try:

            decoder = json.JSONDecoder()

            datos_json, _ = decoder.raw_decode(
                fragmento
            )

        except json.JSONDecodeError:

            print(
                "No se pudo interpretar "
                "la respuesta del verificador."
            )

            continue

        confirmada = datos_json.get(
            "confirmada",
            False
        )

        if confirmada is True:

            relacion_confirmada = {
                "tipo": tipo,
                "requisitos": relacion.get(
                    "requisitos",
                    []
                ),
                "descripcion": html.unescape(
                    datos_json.get(
                        "descripcion",
                        ""
                    )
                )
            }

            relaciones_confirmadas.append(
                relacion_confirmada
            )

    print(
        f"Relaciones confirmadas por el verificador: "
        f"{len(relaciones_confirmadas)}"
    )

    return {
        "problemas_entre_requisitos":
            relaciones_confirmadas
    }

# --------------------------------------------------
# 7. Agente revisor relaciones
# --------------------------------------------------    

def agente_relaciones(estado: EstadoMultiagente):

    print("Ejecutando agente de relaciones...")

    requisitos = estado["requisitos_clasificados"]

    if not requisitos:
        print(
            "No hay requisitos clasificados. "
            "Se omite el análisis de relaciones."
        )

        return {
            "problemas_entre_requisitos": []
        }

    prompt = f"""
Analiza las relaciones entre los siguientes requisitos software.

Tu única tarea es detectar:

- contradicción: dos requisitos establecen condiciones incompatibles
  y no pueden cumplirse simultáneamente;

- duplicidad: dos requisitos expresan esencialmente la misma
  funcionalidad u obligación sin introducir condiciones incompatibles.

No debes:
- detectar ambigüedades;
- detectar requisitos incompletos;
- modificar los requisitos;
- cambiar su clasificación;
- añadir requisitos nuevos;
- inventar relaciones que no estén justificadas por el texto.

Antes de marcar una duplicidad:
- comprueba que los requisitos describen realmente la misma acción
  o la misma obligación;
- no marques como duplicados requisitos con acciones, actores
  o finalidades diferentes.

Antes de marcar una contradicción:
- comprueba que las condiciones de ambos requisitos no puedan
  cumplirse simultáneamente.

Si dos requisitos tratan temas diferentes, no debe existir ninguna
relación entre ellos.

Reglas importantes:

- Basa el análisis únicamente en el contenido explícito de los requisitos.

- No supongas consecuencias técnicas, dependencias o efectos que no estén escritos.

- No consideres que dos requisitos son contradictorios solo porque uno pueda influir
  en el rendimiento, seguridad, usabilidad u otra característica del otro.

- Solo existe contradicción cuando el texto de los requisitos contiene condiciones
  explícitamente incompatibles.

- Solo existe duplicidad cuando ambos requisitos describen esencialmente la misma
  acción, obligación o comportamiento.

- Si para justificar una contradicción o duplicidad necesitas hacer una suposición
  que no aparece en los requisitos, no debes marcar ninguna relación.

Antes de devolver la respuesta, verifica que cada relación detectada pueda justificarse
directamente con frases presentes en los requisitos, sin introducir información nueva.  

Devuelve únicamente JSON válido con esta estructura:

{{
  "problemas_entre_requisitos": [
    {{
      "tipo": "<contradicción o duplicidad>",
      "requisitos": ["R1", "R2"],
      "descripcion": "<descripcion del problema>"
    }}
  ]
}}

Si no existe ninguna contradicción ni duplicidad, usa:

"problemas_entre_requisitos": []

Requisitos a analizar:

{json.dumps(requisitos, ensure_ascii=False)}
"""

    datos = {
        "model": MODELO,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": TEMPERATURA
        }
    }

    respuesta = requests.post(
        URL_OLLAMA,
        json=datos,
        timeout=300
    )

    resultado = respuesta.json()
    texto_respuesta = resultado["response"].strip()

    print("\nRespuesta del agente de relaciones:")
    print(texto_respuesta)

    # Limpiar respuesta
    if "```json" in texto_respuesta:

        inicio = texto_respuesta.find("```json") + len("```json")

        fin = texto_respuesta.find(
            "```",
            inicio
        )

        if fin != -1:
            texto_respuesta = texto_respuesta[
                inicio:fin
            ].strip()

    else:

        inicio = texto_respuesta.find("{")
        fin = texto_respuesta.rfind("}")

        if inicio != -1 and fin != -1:
            texto_respuesta = texto_respuesta[
                inicio:fin + 1
            ].strip()

    try:
        datos_json = json.loads(texto_respuesta)

        problemas = datos_json.get(
            "problemas_entre_requisitos",
            []
        )

        if not isinstance(problemas, list):
            problemas = []

        for problema in problemas:

            problema["tipo"] = problema.get(
                "tipo",
                ""
            )

            problema["requisitos"] = problema.get(
                "requisitos",
                []
            )

            problema["descripcion"] = html.unescape(
                problema.get(
                    "descripcion",
                    ""
                )
            )

        print(
            f"Problemas entre requisitos detectados: "
            f"{len(problemas)}"
        )

        return {
            "problemas_entre_requisitos": problemas
        }

    except json.JSONDecodeError as error:

        print(
            "Error: el agente de relaciones "
            "no ha devuelto JSON válido."
        )

        print(f"Detalle del error: {error}")

        return {
            "problemas_entre_requisitos": []
        }


# --------------------------------------------------
# 8. Capa de verificación
# --------------------------------------------------

def agente_verificacion(estado: EstadoMultiagente):

    print("Ejecutando capa de verificación...")

    requisitos_clasificados = estado.get(
        "requisitos_clasificados",
        []
    )

    problemas_locales = estado.get(
        "problemas_locales",
        []
    )

    problemas_entre_requisitos = estado.get(
        "problemas_entre_requisitos",
        []
    )

    requisitos_finales = []

    for requisito in requisitos_clasificados:

        problemas = [
            problema
            for problema in problemas_locales
            if problema.get("requisito")
            == requisito.get("id")
        ]

        requisito_final = {
            "id": requisito.get(
                "id",
                ""
            ),
            "texto": requisito.get(
                "texto",
                ""
            ),
            "tipo": requisito.get(
                "tipo",
                ""
            ),
            "categoria_no_funcional":
                requisito.get(
                    "categoria_no_funcional",
                    None
                ),
            "problemas": problemas
        }

        requisitos_finales.append(
            requisito_final
        )

    resultado = {
        "requisitos": requisitos_finales,
        "problemas_entre_requisitos":
            problemas_entre_requisitos
    }

    return {
        "resultado_final": resultado
    }


# --------------------------------------------------
# 9. Crear el grafo
# --------------------------------------------------

grafo = StateGraph(EstadoMultiagente)

grafo.add_node(
    "extraccion",
    agente_extraccion
)

grafo.add_node(
    "clasificacion",
    agente_clasificacion
)

grafo.add_node(
    "revision_local",
    agente_revision_local
)

#grafo.add_node(
#    "relaciones",
#    agente_relaciones
#)

grafo.add_node(
    "contradicciones",
    agente_contradicciones
)

grafo.add_node(
    "duplicidades",
    agente_duplicidades
)

grafo.add_node(
    "verificacion",
    agente_verificacion
)

grafo.add_node(
    "verificador_relaciones",
    agente_verificador_relaciones
)


# --------------------------------------------------
# 10. Definir el flujo
# --------------------------------------------------

grafo.add_edge(
    START,
    "extraccion"
)

grafo.add_edge(
    "extraccion",
    "clasificacion"
)

grafo.add_edge(
    "clasificacion",
    "revision_local"
)

grafo.add_edge(
    "revision_local",
    "contradicciones"
)

grafo.add_edge(
    "contradicciones",
    "duplicidades"
)

grafo.add_edge(
    "duplicidades",
    "verificador_relaciones"
)

grafo.add_edge(
    "verificador_relaciones",
    "verificacion"
)

grafo.add_edge(
    "verificacion",
    END
)


# --------------------------------------------------
# 11. Compilar el grafo
# --------------------------------------------------

sistema = grafo.compile()


# --------------------------------------------------
# 12. Estado inicial
# --------------------------------------------------

# --------------------------------------------------
# Caso de prueba
# --------------------------------------------------

ruta_caso = Path(
    "datos/caso_prueba_04.txt"
)

texto_caso = ruta_caso.read_text(
    encoding="utf-8"
)

estado_inicial = {
    "texto_original": texto_caso,
    "requisitos_extraidos": [],
    "requisitos_clasificados": [],
    "problemas_locales": [],
    "contradicciones": [],
    "duplicidades": [],
    "problemas_entre_requisitos": [],
    "resultado_final": {}
}

# --------------------------------------------------
# 13. Ejecutar
# --------------------------------------------------

inicio_tiempo = time.time()
resultado = sistema.invoke(
    estado_inicial
)

fin_tiempo = time.time()

tiempo_ejecucion = (
    fin_tiempo - inicio_tiempo
)

print(
    f"\nTiempo de ejecución: "
    f"{tiempo_ejecucion:.2f} segundos"
)

print("\nResultado final:")
print(
    resultado["resultado_final"]
)

# --------------------------------------------------
# Guardar resultado
# --------------------------------------------------

carpeta_resultados = Path("resultados")

carpeta_resultados.mkdir(
    exist_ok=True
)

nombre_caso = ruta_caso.stem

run = 1

while (
    carpeta_resultados /
    f"{nombre_caso}_multiagente_run_{run:02d}.json"
).exists():

    run += 1

ruta_resultado = (
    carpeta_resultados /
    f"{nombre_caso}_multiagente_run_{run:02d}.json"
)

datos_guardar = {
    "caso": nombre_caso,
    "arquitectura": "multiagente",
    "modelo": MODELO,
    "temperatura": TEMPERATURA,
    "run": run,
    "tiempo_ejecucion_segundos":
        round(tiempo_ejecucion, 2),
    "resultado": resultado[
        "resultado_final"
    ]
}

with ruta_resultado.open(
    "w",
    encoding="utf-8"
) as archivo:

    json.dump(
        datos_guardar,
        archivo,
        ensure_ascii=False,
        indent=4
    )

print(
    f"\nResultado guardado en: "
    f"{ruta_resultado}"
)