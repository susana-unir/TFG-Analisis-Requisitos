import html
from pathlib import Path
from statistics import mean


def limpiar_markdown(texto):
    """Elimina posibles bloques Markdown alrededor de una respuesta JSON."""
    texto = texto.strip()

    if texto.startswith("```json"):
        texto = texto[7:]
    elif texto.startswith("```"):
        texto = texto[3:]

    if texto.endswith("```"):
        texto = texto[:-3]

    return texto.strip()


def normalizar_resultado(datos_json):
    """Normaliza la estructura devuelta por el modelo sin corregir su contenido semántico."""
    requisitos = datos_json.get("requisitos", [])

    if not isinstance(requisitos, list):
        requisitos = []

    for requisito in requisitos:
        requisito["id"] = requisito.get("id", "")
        requisito["texto"] = html.unescape(requisito.get("texto", ""))
        requisito["tipo"] = requisito.get("tipo", "")
        requisito["categoria_no_funcional"] = requisito.get(
            "categoria_no_funcional", None
        )

        problemas = requisito.get("problemas", [])
        if not isinstance(problemas, list):
            problemas = []

        for problema in problemas:
            problema["tipo"] = problema.get("tipo", "")
            problema["descripcion"] = html.unescape(
                problema.get("descripcion", "")
            )

        requisito["problemas"] = problemas

    datos_json["requisitos"] = requisitos

    problemas_entre_requisitos = datos_json.get(
        "problemas_entre_requisitos", []
    )

    if not isinstance(problemas_entre_requisitos, list):
        problemas_entre_requisitos = []

    for problema in problemas_entre_requisitos:
        problema["tipo"] = problema.get("tipo", "")
        problema["requisitos"] = problema.get("requisitos", [])
        problema["descripcion"] = html.unescape(
            problema.get("descripcion", "")
        )

    datos_json["problemas_entre_requisitos"] = problemas_entre_requisitos

    return datos_json


def siguiente_archivo_resultado(caso, carpeta="resultados", arquitectura="agente_unico"):
    """Devuelve el primer nombre de archivo disponible para una nueva ejecución."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)

    numero_run = 1

    while True:
        nombre = carpeta / (
            f"{caso}_{arquitectura}_run_{numero_run:02d}.json"
        )

        if not nombre.exists():
            return numero_run, nombre

        numero_run += 1


def calcular_resumen_tiempos(tiempos):
    """Calcula media, mínimo y máximo de una lista de tiempos."""
    if not tiempos:
        raise ValueError("La lista de tiempos no puede estar vacía.")

    return {
        "media": mean(tiempos),
        "minimo": min(tiempos),
        "maximo": max(tiempos),
    }
