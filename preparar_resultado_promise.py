"""Prepara una copia de un resultado PROMISE conservando los textos originales.

No llama a Ollama, no cambia clasificaciones y no modifica el JSON original.

Ejemplo:
    py preparar_resultado_promise.py datos/evaluacion_promise/entradas/promise_p01_lote_001.txt resultados/promise_p01_lote_001_multiagente_run_02.json
"""

import argparse
import copy
import json
from pathlib import Path


def leer_originales(ruta):
    """Lee las líneas 'R1: texto' del lote y devuelve un diccionario."""
    originales = {}

    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue

        identificador, separador, texto = linea.partition(": ")
        if not separador or not identificador.startswith("R") or not identificador[1:].isdigit():
            raise ValueError(f"Línea de entrada incorrecta: {linea}")
        if identificador in originales:
            raise ValueError(f"Identificador repetido en la entrada: {identificador}")
        originales[identificador] = texto

    if not originales:
        raise ValueError("No hay requisitos en el archivo de entrada")

    return originales


def normalizar_espacios(texto):
    """Ignora espacios repetidos, sin eliminar palabras ni puntuación."""
    return " ".join(texto.split())


def preparar_resultado(originales, datos):
    """Crea una copia y registra los cambios de texto sin cambiar las etiquetas."""
    # Trabajar sobre una copia para no alterar los datos originales.
    preparado = copy.deepcopy(datos)

    # El agente único guarda 'requisitos' directamente.
    # El multiagente los guarda dentro de 'resultado'.
    contenido = preparado.get("resultado", preparado)
    if not isinstance(contenido, dict):
        raise ValueError("El contenido del resultado no es válido")

    requisitos = contenido.get("requisitos")
    if not isinstance(requisitos, list):
        raise ValueError("No se ha encontrado la lista de requisitos")

    encontrados = set()
    cambios = []

    for requisito in requisitos:
        if not isinstance(requisito, dict):
            raise ValueError("Hay un requisito con un formato incorrecto")

        identificador = requisito.get("id")
        texto_modelo = requisito.get("texto")

        if identificador not in originales:
            raise ValueError(f"Identificador desconocido: {identificador}")
        if identificador in encontrados:
            raise ValueError(f"Identificador repetido: {identificador}")
        if not isinstance(texto_modelo, str):
            raise ValueError(f"El requisito {identificador} no tiene texto válido")

        encontrados.add(identificador)
        texto_original = originales[identificador]

        # Registrar si el modelo cambió espacios o contenido.
        if texto_modelo != texto_original:
            solo_espacios = (
                normalizar_espacios(texto_modelo)
                == normalizar_espacios(texto_original)
            )
            cambios.append({
                "id": identificador,
                "tipo_cambio": "solo_espacios" if solo_espacios else "contenido_o_puntuacion",
                "texto_devuelto_por_modelo": texto_modelo,
            })

        # El texto presentado para evaluar será siempre el del lote PROMISE.
        # NO se modifica 'tipo', 'categoria_no_funcional' ni 'problemas'.
        requisito["texto"] = texto_original

    faltantes = [ident for ident in originales if ident not in encontrados]
    if faltantes:
        raise ValueError(f"Faltan requisitos: {', '.join(faltantes)}")

    # La información de control se añade fuera del resultado del modelo.
    preparado["control_textos_promise"] = {
        "requisitos_comprobados": len(originales),
        "textos_diferentes": len(cambios),
        "detalle_cambios": cambios,
    }
    return preparado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrada", type=Path, help="Lote original PROMISE (.txt)")
    parser.add_argument("resultado", type=Path, help="JSON generado por el agente")
    args = parser.parse_args()

    try:
        originales = leer_originales(args.entrada)
        datos = json.loads(args.resultado.read_text(encoding="utf-8"))
        preparado = preparar_resultado(originales, datos)

        # Guardar la copia en otra carpeta, sin sobrescribir el JSON original.
        carpeta = Path("resultados/evaluacion_preparada")
        carpeta.mkdir(parents=True, exist_ok=True)
        destino = carpeta / f"{args.resultado.stem}_preparado.json"
        if destino.exists():
            raise ValueError(f"El archivo de salida ya existe: {destino}")

        destino.write_text(
            json.dumps(preparado, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}")
        return 1

    control = preparado["control_textos_promise"]
    print(f"Requisitos comprobados: {control['requisitos_comprobados']}")
    print(f"Textos con diferencias: {control['textos_diferentes']}")
    for cambio in control["detalle_cambios"]:
        print(f"  {cambio['id']}: {cambio['tipo_cambio']}")
    print(f"Copia preparada guardada en: {destino}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
