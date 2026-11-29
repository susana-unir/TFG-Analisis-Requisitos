import requests
import json
import html
import time
import os
from pathlib import Path
import argparse

URL_OLLAMA = "http://localhost:11434/api/generate"
MODELO = "llama3.2:3b"
ESQUEMA_SALIDA = {
    "type": "object",
    "properties": {
        "requisitos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {
                        "type": "string"
                    },
                    "texto": {
                        "type": "string"
                    },
                    "tipo": {
                        "type": "string",
                        "enum": ["funcional", "no funcional"]
                    },
                    "categoria_no_funcional": {
                        "type": ["string", "null"]
                    },
                    "problemas": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "tipo": {
                                    "type": "string",
                                    "enum": ["ambigüedad", "incompleto"]
                                },
                                "descripcion": {
                                    "type": "string"
                                }
                            },
                            "required": [
                                "tipo",
                                "descripcion"
                            ]
                        }
                    }
                },
                "required": [
                    "id",
                    "texto",
                    "tipo",
                    "categoria_no_funcional",
                    "problemas"
                ]
            }
        },
        "problemas_entre_requisitos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {
                        "type": "string",
                        "enum": ["contradicción", "duplicidad"]
                    },
                    "requisitos": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },
                    "descripcion": {
                        "type": "string"
                    }
                },
                "required": [
                    "tipo",
                    "requisitos",
                    "descripcion"
                ]
            }
        }
    },
    "required": [
        "requisitos",
        "problemas_entre_requisitos"
    ]
}
TEMPERATURA = 0.2

# --------------------------------------------------
# 1. Archivo de entrada
# --------------------------------------------------
parser = argparse.ArgumentParser()

parser.add_argument(
    "archivo",
    nargs="?",
    default="datos/caso_prueba_04.txt",
    help="Ruta del archivo de requisitos"
)

args = parser.parse_args()

archivo_entrada = Path(args.archivo)

if not archivo_entrada.is_file():
    parser.error(f"No existe el archivo: {archivo_entrada}")

caso = archivo_entrada.stem

# --------------------------------------------------
# 2. Leer requisitos desde el archivo
# --------------------------------------------------
with open(
    archivo_entrada,
    "r",
    encoding="utf-8"
) as archivo:
    texto_requisitos = archivo.read()

# --------------------------------------------------
# 3. Prompt del agente único
# --------------------------------------------------
prompt = f"""
Analiza el siguiente texto relacionado con requisitos software.

Tareas:

1. Identifica todos los requisitos presentes en el texto.

2. Clasifica cada requisito como:
   - "funcional": describe una acción, servicio o comportamiento que debe realizar el sistema.
   - "no funcional": describe una propiedad, restricción o característica de calidad del sistema,
     por ejemplo rendimiento, seguridad, disponibilidad o usabilidad.

3. Si el requisito es no funcional, indica su categoría cuando sea posible.

4. Detecta problemas reales:
   - ambigüedad: expresión vaga, no medible o que puede interpretarse de distintas formas;
   - contradicción: dos requisitos establecen condiciones incompatibles.
     Por ejemplo, si uno permite una acción a todos los usuarios y otro limita
     esa misma acción únicamente a un grupo concreto;
   - duplicidad: dos requisitos expresan la misma obligación o comportamiento
     sin introducir condiciones incompatibles.
   - incompleto: falta información necesaria para comprender o verificar el requisito.

Antes de clasificar una relación como duplicidad, comprueba que los dos requisitos
no contengan restricciones diferentes o incompatibles. Si las condiciones no pueden
cumplirse simultáneamente, clasifícala como contradicción.

5. No añadas requisitos ni información que no aparezca en el texto.

6. Expresiones como "rápidamente", "fácil de usar", "cuando sea necesario",
   "adecuado" o similares deben marcarse como ambigüedad si no incluyen un criterio medible.

7. Cada problema detectado debe asociarse únicamente al requisito al que corresponde.
   No asignes a un requisito problemas provocados por palabras o expresiones que aparezcan
   en otro requisito.

8. Antes de devolver la respuesta, comprueba que cada problema está asociado
   al requisito correcto.

9. Devuelve únicamente JSON válido, sin explicaciones fuera del JSON.

El JSON debe tener esta estructura:

{{
  "requisitos": [
    {{
      "id": "R1",
      "texto": "<texto original>",
      "tipo": "<funcional o no funcional>",
      "categoria_no_funcional": "<categoria o null>",
      "problemas": [
        {{
          "tipo": "<ambigüedad o incompleto>",
          "descripcion": "<descripcion generada a partir del requisito>"
        }}
      ]
    }}
  ],
  "problemas_entre_requisitos": [
    {{
      "tipo": "<contradicción o duplicidad>",
      "requisitos": ["R1", "R2"],
      "descripcion": "<descripcion del problema detectado entre los requisitos>"
    }}
  ]
}}


Importante:
- No copies literalmente los textos entre < >.
- La descripción del problema debe explicar el problema concreto detectado.
- Si no existe ningún problema, usa una lista vacía: [].

IMPORTANTE SOBRE EL IDIOMA Y EL TEXTO ORIGINAL:

Los requisitos de entrada pueden estar escritos en inglés.

No traduzcas los requisitos al español ni a ningún otro idioma.

Debes conservar exactamente el texto original de cada requisito,
sin reformularlo, resumirlo ni corregirlo.

El campo "texto" debe contener literalmente el requisito recibido.

Puedes escribir las descripciones de los problemas en español.

La clasificación debe basarse en el significado del requisito
original, independientemente de su idioma.

Texto a analizar:

{texto_requisitos}
"""

# --------------------------------------------------
# 4. Datos enviados a Ollama
# --------------------------------------------------
datos = {
    "model": MODELO,
    "prompt": prompt,
    "stream": False,
    "format": ESQUEMA_SALIDA,
    "options": {
        "temperature": TEMPERATURA
    }
}

# --------------------------------------------------
# 5. Ejecutar el modelo y medir el tiempo
# --------------------------------------------------
print("Enviando petición a Ollama...")

inicio = time.time()

respuesta = requests.post(
    URL_OLLAMA,
    json=datos,
    timeout=300
)

fin = time.time()
tiempo_ejecucion = fin - inicio

print("Respuesta recibida.")


resultado = respuesta.json()
texto_respuesta = resultado["response"]

print(texto_respuesta)


# --------------------------------------------------
# 7. Convertir y normalizar el JSON
# --------------------------------------------------
try:
    datos_json = json.loads(texto_respuesta)

    # Normalizar todos los requisitos
    for requisito in datos_json.get("requisitos", []):

        # Asegurar que exista el campo id
        requisito["id"] = requisito.get("id", "")

        # Asegurar que exista el texto y limpiar entidades HTML
        requisito["texto"] = html.unescape(
            requisito.get("texto", "")
        )

        # Asegurar que exista el tipo
        requisito["tipo"] = requisito.get("tipo", "")

        # Asegurar que exista la categoría no funcional
        requisito["categoria_no_funcional"] = requisito.get(
            "categoria_no_funcional",
            None
        )

        # Asegurar que exista la lista de problemas
        problemas = requisito.get("problemas", [])

        # Si por algún motivo no fuera una lista
        if not isinstance(problemas, list):
            problemas = []

        # Normalizar también cada problema
        for problema in problemas:
            problema["tipo"] = problema.get("tipo", "")

            problema["descripcion"] = html.unescape(
                problema.get("descripcion", "")
            )

        requisito["problemas"] = problemas

        # Normalizar problemas entre requisitos
        problemas_entre_requisitos = datos_json.get(
    "problemas_entre_requisitos",
    []
)

        if not isinstance(problemas_entre_requisitos, list):
          problemas_entre_requisitos = []

        for problema in problemas_entre_requisitos:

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

    datos_json["problemas_entre_requisitos"] = (
      problemas_entre_requisitos
    )  


    # --------------------------------------------------
    # 8. Buscar número de ejecución disponible
    # --------------------------------------------------
    os.makedirs("resultados", exist_ok=True)

    numero_run = 1

    while True:

        nombre_salida = (
            f"resultados/"
            f"{caso}_agente_unico_run_{numero_run:02d}.json"
        )

        if not os.path.exists(nombre_salida):
            break

        numero_run += 1


 # --------------------------------------------------
    # 9. Preparar resultado final
    # --------------------------------------------------

    salida_final = {
        "modelo": MODELO,
        "temperatura": TEMPERATURA,
        "arquitectura": "agente_unico",
        "caso": caso,
        "run": numero_run,
        "tiempo_ejecucion_segundos": round(
            tiempo_ejecucion,
            2
        ),
        "requisitos": datos_json.get("requisitos", []),
        "problemas_entre_requisitos": datos_json.get(
          "problemas_entre_requisitos",
          []
        )
    }

      # --------------------------------------------------
    # 10. Guardar resultado
    # --------------------------------------------------

    with open(
        nombre_salida,
        "w",
        encoding="utf-8"
    ) as archivo:
        json.dump(
            salida_final,
            archivo,
            ensure_ascii=False,
            indent=4
        )

    print(
        f"Resultado guardado en {nombre_salida}"
    )

except json.JSONDecodeError:
    print("La respuesta no tiene un formato JSON válido.")