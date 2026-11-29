"""Compara los resultados de PROMISE del agente único y del multiagente.

Un lote:
    py analizar_resultados.py unico_preparado.json multi_preparado.json

Los diez lotes de la evaluación definitiva:
    py analizar_resultados.py --todos

Este programa solo lee archivos: no modifica JSON ni ejecuta Ollama.
"""

import csv
import json
import sys
from pathlib import Path


# Los archivos que ya existen en el proyecto.
ARCHIVO_ETIQUETAS = Path("datos/evaluacion_promise/referencias/etiquetas_promise.csv")
CARPETA_PREPARADOS = Path("resultados/evaluacion_preparada")

# Muestra fijada ANTES de ejecutar la evaluación. No incluye el lote piloto.
LOTES = [
    "promise_p02_lote_003",
    "promise_p03_lote_004",
    "promise_p04_lote_001",
    "promise_p05_lote_004",
    "promise_p06_lote_004",
    "promise_p07_lote_002",
    "promise_p08_lote_004",
    "promise_p09_lote_002",
    "promise_p10_lote_003",
    "promise_p12_lote_002",
]


def leer_resultado(ruta):
    # Leer el JSON preparado sin modificarlo.
    with open(ruta, encoding="utf-8") as archivo:
        datos = json.load(archivo)

    # El multiagente puede guardar los requisitos dentro de "resultado".
    resultado = datos.get("resultado", datos)
    requisitos = {}
    for requisito in resultado["requisitos"]:
        identificador = requisito["id"]
        if identificador in requisitos:
            raise ValueError(f"Identificador repetido: {identificador} en {ruta}")
        requisitos[identificador] = requisito

    return requisitos, datos.get("tiempo_ejecucion_segundos")


def leer_etiquetas(caso):
    # Buscar las respuestas correctas SOLO del lote que analizamos.
    etiquetas = {}
    with open(ARCHIVO_ETIQUETAS, encoding="utf-8-sig", newline="") as archivo:
        for fila in csv.DictReader(archivo):
            if fila["caso"] == caso:
                identificador = fila["id_requisito"]
                if identificador in etiquetas:
                    raise ValueError(f"Etiqueta duplicada: {caso}, {identificador}")
                etiquetas[identificador] = fila

    if not etiquetas:
        raise ValueError(f"No hay etiquetas para {caso}")
    return etiquetas


def calcular(requisitos, etiquetas):
    # Comprobar que no falta ningún requisito ni hay requisitos adicionales.
    if set(requisitos) != set(etiquetas):
        raise ValueError("Los identificadores no coinciden con PROMISE")

    # VP: no funcional correctamente detectado.
    # FP: funcional marcado como no funcional.
    # FN: no funcional marcado como funcional.
    datos = {"total": 0, "aciertos": 0, "vp": 0, "fp": 0, "fn": 0,
             "nfr": 0, "categorias": 0}
    errores = []

    for identificador, referencia in etiquetas.items():
        esperado = referencia["tipo_esperado"]
        predicho = requisitos[identificador]["tipo"]
        if predicho not in ("funcional", "no funcional"):
            raise ValueError(f"Clasificación desconocida en {identificador}: {predicho}")

        datos["total"] += 1
        if esperado == "no funcional":
            datos["nfr"] += 1

        if esperado == predicho:
            datos["aciertos"] += 1
        else:
            errores.append(f"{identificador}: esperado={esperado}, obtenido={predicho}")

        if esperado == "no funcional" and predicho == "no funcional":
            datos["vp"] += 1
            if requisitos[identificador].get("categoria_no_funcional") == referencia["categoria_esperada"]:
                datos["categorias"] += 1
        elif esperado == "funcional" and predicho == "no funcional":
            datos["fp"] += 1
        elif esperado == "no funcional" and predicho == "funcional":
            datos["fn"] += 1

    return datos, errores


def mostrar_metricas(nombre, datos, tiempo, errores=None):
    # Calcular las métricas sumando primero todos los aciertos y errores.
    vp, fp, fn = datos["vp"], datos["fp"], datos["fn"]
    exactitud = datos["aciertos"] / datos["total"]
    precision = vp / (vp + fp) if vp + fp else 0
    exhaustividad = vp / (vp + fn) if vp + fn else 0
    f1 = 2 * vp / (2 * vp + fp + fn) if 2 * vp + fp + fn else 0

    print(f"\n--- {nombre} ---")
    print(f"Requisitos evaluados: {datos['total']}")
    print(f"Exactitud:      {exactitud:.2%}")
    print(f"Precisión:      {precision:.2%}")
    print(f"Exhaustividad:  {exhaustividad:.2%}")
    print(f"F1:            {f1:.2%}")
    print(f"Categoría NFR: {datos['categorias']}/{datos['nfr']} correctas")
    if tiempo is not None:
        print(f"Tiempo total:   {tiempo:.2f} segundos")
    if errores is not None:
        print("Errores de clasificación:")
        for error in errores:
            print(f"  {error}")
        if not errores:
            print("  Ninguno")


def analizar_lote(caso, ruta_unico, ruta_multi):
    # Los dos agentes se comparan con las mismas etiquetas de PROMISE.
    etiquetas = leer_etiquetas(caso)
    unico, tiempo_unico = leer_resultado(ruta_unico)
    multi, tiempo_multi = leer_resultado(ruta_multi)
    datos_unico, errores_unico = calcular(unico, etiquetas)
    datos_multi, errores_multi = calcular(multi, etiquetas)
    return (datos_unico, tiempo_unico, errores_unico,
            datos_multi, tiempo_multi, errores_multi)


def analizar_todos():
    # Acumulamos resultados de los diez lotes, SIN incluir las pruebas piloto.
    nombres = ("AGENTE ÚNICO", "MULTIAGENTE")
    totales = [{"total": 0, "aciertos": 0, "vp": 0, "fp": 0,
                "fn": 0, "nfr": 0, "categorias": 0} for _ in nombres]
    tiempos = [0, 0]

    for caso in LOTES:
        ruta_unico = CARPETA_PREPARADOS / f"{caso}_agente_unico_run_01_preparado.json"
        ruta_multi = CARPETA_PREPARADOS / f"{caso}_multiagente_run_01_preparado.json"
        datos_u, tiempo_u, _, datos_m, tiempo_m, _ = analizar_lote(caso, ruta_unico, ruta_multi)

        # Cada lote definitivo debe contener exactamente diez requisitos.
        if datos_u["total"] != 10 or datos_m["total"] != 10:
            raise ValueError(f"El lote {caso} no contiene diez requisitos")
        if tiempo_u is None or tiempo_m is None:
            raise ValueError(f"Falta el tiempo de ejecución en {caso}")

        for posicion, datos in enumerate((datos_u, datos_m)):
            for clave in totales[posicion]:
                totales[posicion][clave] += datos[clave]
        tiempos[0] += tiempo_u
        tiempos[1] += tiempo_m
        print(f"Lote comprobado: {caso}")

    print("\n========== RESULTADOS GLOBALES ==========")
    for posicion, nombre in enumerate(nombres):
        mostrar_metricas(nombre, totales[posicion], tiempos[posicion])
        print(f"Tiempo medio por lote: {tiempos[posicion] / len(LOTES):.2f} segundos")


def main():
    try:
        if len(sys.argv) == 2 and sys.argv[1] == "--todos":
            analizar_todos()
        elif len(sys.argv) == 3:
            ruta_unico = Path(sys.argv[1])
            ruta_multi = Path(sys.argv[2])
            caso_unico = ruta_unico.name.split("_agente_unico_run_")[0]
            caso_multi = ruta_multi.name.split("_multiagente_run_")[0]
            if caso_unico != caso_multi or not caso_unico.startswith("promise_"):
                raise ValueError("Los archivos deben ser del mismo lote PROMISE")
            datos_u, tiempo_u, errores_u, datos_m, tiempo_m, errores_m = analizar_lote(
                caso_unico, ruta_unico, ruta_multi)
            print(f"Lote evaluado: {caso_unico}")
            mostrar_metricas("AGENTE ÚNICO", datos_u, tiempo_u, errores_u)
            mostrar_metricas("MULTIAGENTE", datos_m, tiempo_m, errores_m)
        else:
            print("Uso:")
            print("  py analizar_resultados.py --todos")
            print("  py analizar_resultados.py unico_preparado.json multi_preparado.json")
            return 1
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
