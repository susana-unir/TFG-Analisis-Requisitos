"""Genera una especificación de requisitos en Markdown desde un JSON del TFG.

La misma plantilla se utiliza para los resultados del agente único y del
sistema multiagente. No invoca modelos de lenguaje ni modifica el análisis.

Uso:
    py generar_documentacion.py resultados/caso_prueba_04_agente_unico_run_06.json
    py generar_documentacion.py resultados/caso_prueba_04_multiagente_run_06.json
"""

import argparse
import json
from pathlib import Path


def texto_seguro(valor):
    """Convierte texto de origen en una sola línea Markdown, sin interpretarlo."""
    if valor is None:
        return ""
    texto = str(valor).replace("\r", " ").replace("\n", " ")
    # Las barras y los símbolos Markdown se representan como texto literal.
    for simbolo in ("\\", "`", "*", "_", "[", "]", "<", ">", "|"):
        texto = texto.replace(simbolo, "\\" + simbolo)
    return " ".join(texto.split())


def requerir_lista(datos, clave):
    valor = datos.get(clave, [])
    if not isinstance(valor, list):
        raise ValueError(f"El campo '{clave}' debe ser una lista.")
    return valor


def generar_texto(datos):
    """Construye un informe Markdown, sin inferir requisitos nuevos."""
    if not isinstance(datos, dict):
        raise ValueError("El archivo JSON debe contener un objeto.")
    resultado = datos.get("resultado", datos)
    if not isinstance(resultado, dict):
        raise ValueError("'resultado' debe ser un objeto JSON.")
    requisitos = requerir_lista(resultado, "requisitos")
    relaciones = requerir_lista(resultado, "problemas_entre_requisitos")
    for requisito in requisitos:
        if not isinstance(requisito, dict):
            raise ValueError("Los elementos de 'requisitos' deben ser objetos.")
    for relacion in relaciones:
        if not isinstance(relacion, dict):
            raise ValueError("Los elementos de 'problemas_entre_requisitos' deben ser objetos.")

    lineas = [
        "# Especificación de requisitos software",
        "",
        "> Documento generado automáticamente a partir de los resultados del análisis. "
        "Las observaciones reflejan la salida del modelo y no han sido validadas por una persona.",
        "",
        "## 1. Información de la ejecución",
        "",
    ]
    for etiqueta, clave in (
        ("Caso", "caso"),
        ("Arquitectura", "arquitectura"),
        ("Modelo", "modelo"),
        ("Ejecución", "run"),
    ):
        if clave in datos and datos[clave] is not None:
            lineas.append(f"- **{etiqueta}:** {texto_seguro(datos[clave])}")
    if lineas[-1] == "":
        lineas.append("- Metadatos de ejecución no disponibles.")
    lineas.extend([
        "", "## 2. Requisitos funcionales", "",
    ])
    funcionales = [r for r in requisitos if str(r.get("tipo", "")).strip().lower() == "funcional"]
    no_funcionales = [r for r in requisitos if str(r.get("tipo", "")).strip().lower() == "no funcional"]
    sin_clasificar = [r for r in requisitos if r not in funcionales and r not in no_funcionales]

    def agregar_requisitos(conjunto):
        if not conjunto:
            lineas.append("No se identificaron requisitos en esta sección.")
            lineas.append("")
            return
        for r in conjunto:
            identificador = texto_seguro(r.get("id", "Sin identificador"))
            texto = texto_seguro(r.get("texto", ""))
            lineas.append(f"### {identificador}")
            lineas.append("")
            lineas.append(texto or "Texto no disponible.")
            if r.get("tipo") == "no funcional" and r.get("categoria_no_funcional"):
                lineas.append("")
                lineas.append(f"**Categoría:** {texto_seguro(r['categoria_no_funcional'])}")
            lineas.append("")

    agregar_requisitos(funcionales)
    lineas.extend(["## 3. Requisitos no funcionales", ""])
    agregar_requisitos(no_funcionales)
    if sin_clasificar:
        lineas.extend(["## 4. Requisitos sin clasificación reconocida", ""])
        agregar_requisitos(sin_clasificar)

    lineas.extend(["## 5. Observaciones de calidad por requisito", ""])
    hay_problemas = False
    for requisito in requisitos:
        problemas = requerir_lista(requisito, "problemas")
        for problema in problemas:
            if not isinstance(problema, dict):
                raise ValueError("Cada problema local debe ser un objeto.")
            hay_problemas = True
            identificador = texto_seguro(requisito.get("id", "Sin identificador"))
            tipo = texto_seguro(problema.get("tipo", "Sin tipo"))
            descripcion = texto_seguro(problema.get("descripcion", "Sin descripción"))
            lineas.append(f"- **{identificador} — {tipo}:** {descripcion}")
    if not hay_problemas:
        lineas.append("No se notificaron observaciones locales.")

    lineas.extend(["", "## 6. Relaciones entre requisitos", ""])
    if not relaciones:
        lineas.append("No se notificaron contradicciones ni duplicidades.")
    else:
        for relacion in relaciones:
            ids = relacion.get("requisitos", [])
            if not isinstance(ids, list):
                raise ValueError("'requisitos' de una relación debe ser una lista.")
            refs = ", ".join(texto_seguro(x) for x in ids) or "Sin referencias"
            tipo = texto_seguro(relacion.get("tipo", "Sin tipo"))
            descripcion = texto_seguro(relacion.get("descripcion", "Sin descripción"))
            lineas.append(f"- **{tipo.capitalize()} ({refs}):** {descripcion}")

    lineas.extend([
        "", "## 7. Nota sobre el alcance", "",
        "El documento organiza las salidas del análisis, sin ampliar, completar ni corregir "
        "los requisitos originales. Las clasificaciones y observaciones deben revisarse "
        "antes de utilizarse como especificación aprobada.", "",
    ])
    return "\n".join(lineas)


def generar_archivo(origen, carpeta_salida=Path("documentacion")):
    origen = Path(origen)
    with origen.open("r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    contenido = generar_texto(datos)
    carpeta_salida = Path(carpeta_salida)
    carpeta_salida.mkdir(parents=True, exist_ok=True)
    destino = carpeta_salida / f"{origen.stem}_especificacion.md"
    destino.write_text(contenido, encoding="utf-8")
    return destino


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo_json", type=Path, help="Resultado JSON de una ejecución")
    parser.add_argument("--salida", type=Path, default=Path("documentacion"), help="Carpeta de salida")
    args = parser.parse_args()
    try:
        destino = generar_archivo(args.archivo_json, args.salida)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))
    print(f"Documentación generada en: {destino}")


if __name__ == "__main__":
    main()
