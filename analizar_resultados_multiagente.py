import json
from pathlib import Path
from collections import Counter, defaultdict


CARPETA_RESULTADOS = Path("resultados")
NUM_CASOS = 4
NUM_RUNS = 5


def cargar_resultados(caso):
    resultados = []

    for run in range(1, NUM_RUNS + 1):
        ruta = (
            CARPETA_RESULTADOS
            / f"caso_prueba_{caso:02d}_multiagente_run_{run:02d}.json"
        )

        if not ruta.exists():
            print(f"AVISO: no existe {ruta}")
            continue

        with ruta.open("r", encoding="utf-8") as archivo:
            datos = json.load(archivo)

        resultados.append(datos)

    return resultados


def analizar_tiempos(resultados):
    tiempos = [
        resultado["tiempo_ejecucion_segundos"]
        for resultado in resultados
    ]

    if not tiempos:
        return

    media = sum(tiempos) / len(tiempos)

    print("\nTIEMPOS DE EJECUCIÓN")
    print("--------------------")
    print(f"Media: {media:.2f} segundos")
    print(f"Mínimo: {min(tiempos):.2f} segundos")
    print(f"Máximo: {max(tiempos):.2f} segundos")


def analizar_clasificacion(resultados):
    clasificaciones = defaultdict(list)

    for resultado in resultados:
        requisitos = resultado["resultado"]["requisitos"]

        for requisito in requisitos:
            identificador = requisito["id"]
            tipo = requisito["tipo"]
            categoria = requisito.get("categoria_no_funcional")

            if categoria:
                valor = f"{tipo} ({categoria})"
            else:
                valor = tipo

            clasificaciones[identificador].append(valor)

    print("\nESTABILIDAD DE CLASIFICACIÓN")
    print("----------------------------")

    for identificador in sorted(clasificaciones):
        valores = clasificaciones[identificador]
        conteo = Counter(valores)

        print(f"\n{identificador}:")

        for clasificacion, frecuencia in conteo.items():
            print(
                f"  {clasificacion}: "
                f"{frecuencia}/{len(valores)} ejecuciones"
            )


def analizar_problemas_locales(resultados):
    problemas = defaultdict(list)

    for resultado in resultados:
        requisitos = resultado["resultado"]["requisitos"]

        # Guardamos también ejecuciones sin problemas
        for requisito in requisitos:
            identificador = requisito["id"]
            problemas_requisito = requisito.get("problemas", [])

            tipos_detectados = [
                problema["tipo"]
                for problema in problemas_requisito
            ]

            problemas[identificador].append(tipos_detectados)

    print("\nPROBLEMAS LOCALES")
    print("-----------------")

    for identificador in sorted(problemas):
        ejecuciones = problemas[identificador]

        contador = Counter()

        for tipos in ejecuciones:
            for tipo in set(tipos):
                contador[tipo] += 1

        print(f"\n{identificador}:")

        if not contador:
            print("  Ningún problema detectado")
            continue

        for tipo, frecuencia in contador.items():
            print(
                f"  {tipo}: "
                f"{frecuencia}/{len(ejecuciones)} ejecuciones"
            )

        sin_problemas = sum(
            1 for tipos in ejecuciones if len(tipos) == 0
        )

        if sin_problemas:
            print(
                f"  sin problemas: "
                f"{sin_problemas}/{len(ejecuciones)} ejecuciones"
            )


def normalizar_relacion(relacion):
    tipo = relacion.get("tipo", "")
    requisitos = relacion.get("requisitos", [])

    requisitos_ordenados = tuple(sorted(requisitos))

    return tipo, requisitos_ordenados


def analizar_relaciones(resultados):
    relaciones_por_run = []

    for resultado in resultados:
        relaciones = resultado["resultado"].get(
            "problemas_entre_requisitos",
            []
        )

        relaciones_normalizadas = [
            normalizar_relacion(relacion)
            for relacion in relaciones
        ]

        relaciones_por_run.append(relaciones_normalizadas)

    contador = Counter()

    for relaciones in relaciones_por_run:
        for relacion in set(relaciones):
            contador[relacion] += 1

    print("\nPROBLEMAS ENTRE REQUISITOS")
    print("--------------------------")

    if not contador:
        print("No se detectaron relaciones en ningún run.")
        return

    for (tipo, requisitos), frecuencia in contador.items():
        requisitos_texto = "-".join(requisitos)

        print(
            f"{tipo} {requisitos_texto}: "
            f"{frecuencia}/{len(resultados)} ejecuciones"
        )

    sin_relaciones = sum(
        1
        for relaciones in relaciones_por_run
        if not relaciones
    )

    if sin_relaciones:
        print(
            f"Sin relaciones en el resultado final: "
            f"{sin_relaciones}/{len(resultados)} ejecuciones"
        )


def analizar_caso(caso):
    resultados = cargar_resultados(caso)

    print("\n")
    print("=" * 60)
    print(f"CASO DE PRUEBA {caso:02d}")
    print("=" * 60)

    if not resultados:
        print("No hay resultados disponibles.")
        return

    print(f"Ejecuciones encontradas: {len(resultados)}")

    analizar_tiempos(resultados)
    analizar_clasificacion(resultados)
    analizar_problemas_locales(resultados)
    analizar_relaciones(resultados)


def analizar_todos_los_casos():
    print("=" * 60)
    print("ANÁLISIS DE RESULTADOS DEL SISTEMA MULTIAGENTE")
    print("=" * 60)

    for caso in range(1, NUM_CASOS + 1):
        analizar_caso(caso)


if __name__ == "__main__":
    analizar_todos_los_casos()