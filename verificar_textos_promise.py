"""Comprueba que un resultado de agente conserve los requisitos originales de un lote PROMISE.

Uso:
    py verificar_textos_promise.py datos/evaluacion_promise/entradas/promise_p01_lote_001.txt resultados/promise_p01_lote_001_agente_unico_run_02.json

Solo lee archivos: NO modifica los resultados ni las etiquetas de referencia.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def leer_entrada(ruta: Path) -> dict[str, str]:
    requisitos: dict[str, str] = {}
    for numero, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
        if not linea.strip():
            continue
        identificador, separador, texto = linea.partition(": ")
        if not separador or not identificador.startswith("R") or not identificador[1:].isdigit():
            raise ValueError(f"Formato de entrada incorrecto, línea {numero}: {linea!r}")
        if identificador in requisitos:
            raise ValueError(f"Identificador duplicado en entrada: {identificador}")
        requisitos[identificador] = texto
    if not requisitos:
        raise ValueError("La entrada no contiene requisitos")
    return requisitos


def extraer_requisitos_resultado(datos: dict) -> list[dict]:
    # Agente único: datos["requisitos"]. Multiagente: datos["resultado"]["requisitos"].
    contenedor = datos.get("resultado", datos)
    if not isinstance(contenedor, dict):
        raise ValueError("El campo resultado debe ser un objeto")
    requisitos = contenedor.get("requisitos")
    if not isinstance(requisitos, list):
        raise ValueError("No existe una lista de requisitos en el resultado")
    return requisitos

def normalizar_espacios(texto):
    # Sustituir varios espacios seguidos por uno solo
    # No se modifican las palabras ni los signos de puntuación
    return " ".join(texto.split())

def comprobar(esperados: dict[str, str], obtenidos: list[dict]) -> dict:
    vistos: dict[str, str] = {}
    duplicados: list[str] = []
    registros_invalidos = []
    for indice, req in enumerate(obtenidos, 1):
        if not isinstance(req, dict) or not isinstance(req.get("id"), str) or not isinstance(req.get("texto"), str):
            registros_invalidos.append(indice)
            continue
        identificador = req["id"]
        if identificador in vistos:
            duplicados.append(identificador)
        else:
            vistos[identificador] = req["texto"]
    faltantes = [ident for ident in esperados if ident not in vistos]
    adicionales = [ident for ident in vistos if ident not in esperados]
    # Comparar los textos ignorando diferencias de espacios
    modificados = [
        ident for ident in esperados
        if ident in vistos
        and normalizar_espacios(esperados[ident])
        != normalizar_espacios(vistos[ident])
    ]
    return {
        "esperados": len(esperados), "devueltos": len(obtenidos),
        "faltantes": faltantes, "adicionales": adicionales,
        "duplicados": duplicados, "modificados": modificados,
        "registros_invalidos": registros_invalidos,
        "correcto": not any((faltantes, adicionales, duplicados, modificados, registros_invalidos)),
    }


def main() -> int:

    # Leer los argumentos introducidos en PowerShell
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path)
    parser.add_argument("resultado", type=Path)
    args = parser.parse_args()

    try:
        # Leer los requisitos originales de PROMISE
        esperados = leer_entrada(args.entrada)

        # Leer el archivo JSON generado por el agente
        datos = json.loads(
            args.resultado.read_text(encoding="utf-8")
        )

        # Obtener los requisitos devueltos por el agente
        obtenidos = extraer_requisitos_resultado(datos)

        # Comparar los requisitos originales con los generados
        informe = comprobar(esperados, obtenidos)

    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR al verificar archivos: {exc}")
        return 2

    # Mostrar los requisitos cuyo texto ha sido modificado
    for requisito in obtenidos:

        # Ignorar registros que no tengan los campos necesarios
        if not isinstance(requisito, dict):
            continue

        identificador = requisito.get("id", "")

        if identificador in informe["modificados"]:

            print(f"\nDiferencias en {identificador}:")

            # Mostrar el texto original
            print("ORIGINAL:")
            print(esperados[identificador])

            # Mostrar el texto generado
            print("GENERADO:")
            print(requisito.get("texto", ""))

    # Mostrar el resumen de la comprobación
    print(f"\nRequisitos esperados: {informe['esperados']}")
    print(f"Requisitos devueltos: {informe['devueltos']}")

    for nombre in (
        "faltantes",
        "adicionales",
        "duplicados",
        "modificados",
        "registros_invalidos"
    ):
        print(
            f"{nombre.replace('_', ' ').capitalize()}: "
            f"{informe[nombre] or 'ninguno'}"
        )

    # Indicar si todos los textos coinciden
    if informe["correcto"]:
        print("COMPROBACIÓN CORRECTA")
        return 0
    else:
        print("COMPROBACIÓN CON DIFERENCIAS")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
