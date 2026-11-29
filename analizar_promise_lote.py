"""Compara agente único y multiagente con las etiquetas de PROMISE NFR.

Uso:
    py analizar_resultados.py archivo_agente_unico.json archivo_multiagente.json

Este programa solo lee archivos. No llama a Ollama ni cambia predicciones.
"""

import csv
import json
import sys
from pathlib import Path


# Archivo con las respuestas correctas de PROMISE (no se envía al modelo).
ARCHIVO_ETIQUETAS = Path("datos/evaluacion_promise/referencias/etiquetas_promise.csv")


def leer_resultado(ruta):
    """Obtiene los requisitos de cualquiera de las dos arquitecturas."""
    with open(ruta, encoding="utf-8") as archivo:
        datos = json.load(archivo)

    # El multiagente utiliza 'resultado'; el agente único puede no usarlo.
    resultado = datos.get("resultado", datos)
    requisitos = resultado["requisitos"]

    # Guardar los requisitos por su identificador: R1, R2, etc.
    por_id = {}
    for requisito in requisitos:
        identificador = requisito["id"]
        if identificador in por_id:
            raise ValueError(f"Identificador repetido: {identificador}")
        por_id[identificador] = requisito

    return por_id, datos.get("tiempo_ejecucion_segundos")


def leer_etiquetas(caso):
    """Lee las etiquetas correctas del lote indicado."""
    etiquetas = {}
    with open(ARCHIVO_ETIQUETAS, encoding="utf-8-sig", newline="") as archivo:
        for fila in csv.DictReader(archivo):
            if fila["caso"] == caso:
                etiquetas[fila["id_requisito"]] = fila
    if not etiquetas:
        raise ValueError(f"No se encontraron etiquetas para {caso}")
    return etiquetas


def analizar(nombre, requisitos, etiquetas, tiempo):
    """Calcula métricas para la clase positiva 'no funcional'."""
    # Evitar métricas engañosas si faltan o sobran requisitos.
    if set(requisitos) != set(etiquetas):
        raise ValueError(f"{nombre}: los identificadores no coinciden con PROMISE")

    aciertos = 0
    vp = fp = fn = 0  # Verdaderos positivos, falsos positivos y falsos negativos.
    aciertos_categoria = 0
    errores = []

    for identificador, referencia in etiquetas.items():
        esperado = referencia["tipo_esperado"]
        predicho = requisitos[identificador]["tipo"]

        if predicho not in ("funcional", "no funcional"):
            raise ValueError(f"{nombre}: tipo desconocido en {identificador}: {predicho}")

        if esperado == predicho:
            aciertos += 1
        else:
            errores.append(f"{identificador}: esperado={esperado}, obtenido={predicho}")

        if esperado == "no funcional" and predicho == "no funcional":
            vp += 1
        elif esperado == "funcional" and predicho == "no funcional":
            fp += 1
        elif esperado == "no funcional" and predicho == "funcional":
            fn += 1

        # La categoría es correcta solo cuando ambos coinciden.
        categoria = requisitos[identificador].get("categoria_no_funcional")
        if esperado == "no funcional" and predicho == esperado:
            if categoria == referencia["categoria_esperada"]:
                aciertos_categoria += 1

    total = len(etiquetas)
    n_no_funcionales = sum(
        fila["tipo_esperado"] == "no funcional" for fila in etiquetas.values()
    )
    exactitud = aciertos / total
    precision = vp / (vp + fp) if vp + fp else 0
    exhaustividad = vp / (vp + fn) if vp + fn else 0
    f1 = 2 * precision * exhaustividad / (precision + exhaustividad) if precision + exhaustividad else 0

    print(f"\n--- {nombre} ---")
    print(f"Requisitos evaluados: {total}")
    print(f"Exactitud:      {exactitud:.2%}")
    print(f"Precisión:      {precision:.2%}")
    print(f"Exhaustividad:  {exhaustividad:.2%}")
    print(f"F1:            {f1:.2%}")
    print(f"Categoría NFR: {aciertos_categoria}/{n_no_funcionales} correctas")
    if tiempo is not None:
        print(f"Tiempo:        {tiempo:.2f} segundos")
    print("Errores de clasificación:")
    for error in errores:
        print(f"  {error}")
    if not errores:
        print("  Ninguno")


def main():
    # Pedimos únicamente dos archivos: uno por arquitectura, del mismo lote.
    if len(sys.argv) != 3:
        print("Uso: py analizar_resultados.py unico_preparado.json multi_preparado.json")
        return 1

    ruta_unico = Path(sys.argv[1])
    ruta_multi = Path(sys.argv[2])

    # Extraer el caso de los nombres de archivo, por ejemplo promise_p01_lote_001.
    caso_unico = ruta_unico.name.split("_agente_unico_run_")[0]
    caso_multi = ruta_multi.name.split("_multiagente_run_")[0]
    if caso_unico != caso_multi or not caso_unico.startswith("promise_"):
        print("ERROR: los archivos deben corresponder al mismo lote PROMISE")
        return 1

    try:
        etiquetas = leer_etiquetas(caso_unico)
        unico, tiempo_unico = leer_resultado(ruta_unico)
        multi, tiempo_multi = leer_resultado(ruta_multi)
        print(f"Lote evaluado: {caso_unico}")
        analizar("AGENTE ÚNICO", unico, etiquetas, tiempo_unico)
        analizar("MULTIAGENTE", multi, etiquetas, tiempo_multi)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"ERROR: {error}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
