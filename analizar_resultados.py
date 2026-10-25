import json
from pathlib import Path
from statistics import mean

carpeta_resultados = Path("resultados")

archivos = sorted(
    carpeta_resultados.glob(
        "caso_prueba_04_agente_unico_run_*.json"
    )
)

tiempos = []
ejecuciones = []

for archivo in archivos:
    with open(
        archivo,
        "r",
        encoding="utf-8"
    ) as f:
        datos = json.load(f)

    tiempos.append(
        datos["tiempo_ejecucion_segundos"]
    )

    ejecuciones.append(
        datos["requisitos"]
    )


# --------------------------------------------------
# Resumen de tiempos
# --------------------------------------------------

print(f"Número de ejecuciones: {len(archivos)}")

print(
    f"Tiempo medio: {mean(tiempos):.2f} segundos"
)

print(
    f"Tiempo mínimo: {min(tiempos):.2f} segundos"
)

print(
    f"Tiempo máximo: {max(tiempos):.2f} segundos"
)


# --------------------------------------------------
# Comparación general
# --------------------------------------------------

primer_resultado = ejecuciones[0]

todos_iguales = all(
    resultado == primer_resultado
    for resultado in ejecuciones
)

if todos_iguales:
    print("\nLos resultados de las ejecuciones son iguales.")
else:
    print("\nLos resultados varían entre las ejecuciones.")


# --------------------------------------------------
# Comparación requisito por requisito
# --------------------------------------------------

print("\n--- Comparación por requisito ---")

ids_requisitos = []

for requisito in primer_resultado:
    ids_requisitos.append(
        requisito.get("id", "")
    )


for id_requisito in ids_requisitos:

    print(f"\n{id_requisito}")

    tipos = []
    categorias = []
    problemas_por_run = []

    for numero_run, requisitos in enumerate(
        ejecuciones,
        start=1
    ):

        requisito_encontrado = None

        for requisito in requisitos:
            if requisito.get("id") == id_requisito:
                requisito_encontrado = requisito
                break

        if requisito_encontrado is None:
            print(
                f"Run {numero_run}: requisito no encontrado"
            )
            continue

        tipo = requisito_encontrado.get(
            "tipo",
            ""
        )

        categoria = requisito_encontrado.get(
            "categoria_no_funcional",
            None
        )

        problemas = requisito_encontrado.get(
            "problemas",
            []
        )

        tipos.append(tipo)
        categorias.append(categoria)

        tipos_problemas = [
            problema.get("tipo", "")
            for problema in problemas
        ]

        problemas_por_run.append(
            tipos_problemas
        )

        print(
            f"Run {numero_run}: "
            f"tipo={tipo}, "
            f"categoría={categoria}, "
            f"problemas={tipos_problemas}"
        )


    # --------------------------------------------------
    # Comprobar estabilidad
    # --------------------------------------------------

    if len(set(tipos)) == 1:
        print("Clasificación: estable")
    else:
        print("Clasificación: VARIABLE")

    if len(set(str(categoria) for categoria in categorias)) == 1:
        print("Categoría: estable")
    else:
        print("Categoría: VARIABLE")

    problemas_normalizados = [
        tuple(problemas)
        for problemas in problemas_por_run
    ]

    if len(set(problemas_normalizados)) == 1:
        print("Problemas detectados: estables")
    else:
        print("Problemas detectados: VARIABLES")

# --------------------------------------------------
# Comparación de problemas entre requisitos
# --------------------------------------------------

print("\n--- Problemas entre requisitos ---")

problemas_relacionales_por_run = []

for numero_run, archivo in enumerate(archivos, start=1):

    with open(
        archivo,
        "r",
        encoding="utf-8"
    ) as f:
        datos = json.load(f)

    problemas_relacionales = datos.get(
        "problemas_entre_requisitos",
        []
    )

    problemas_relacionales_por_run.append(
        problemas_relacionales
    )

    if problemas_relacionales:

        print(f"\nRun {numero_run}:")

        for problema in problemas_relacionales:

            tipo = problema.get(
                "tipo",
                ""
            )

            requisitos = problema.get(
                "requisitos",
                []
            )

            print(
                f"- tipo={tipo}, "
                f"requisitos={requisitos}"
            )

    else:
        print(
            f"\nRun {numero_run}: "
            "sin problemas entre requisitos"
        )


# Comprobar si los tipos de problemas relacionales son estables
resumen_relaciones = []

for problemas in problemas_relacionales_por_run:

    resumen_run = []

    for problema in problemas:

        resumen_run.append(
            (
                problema.get("tipo", ""),
                tuple(
                    problema.get(
                        "requisitos",
                        []
                    )
                )
            )
        )

    resumen_relaciones.append(
        tuple(resumen_run)
    )


if len(set(resumen_relaciones)) == 1:
    print(
        "\nProblemas entre requisitos: estables"
    )
else:
    print(
        "\nProblemas entre requisitos: VARIABLES"
    )        