"""Prepara PROMISE NFR (original, inglés) para evaluar arquitecturas de requisitos.

Fuente: Cleland-Huang (2007), copia pública del fichero nfr.arff de tera-PROMISE.
Condiciones de la fuente: CC BY-SA 3.0; conservar atribución y condiciones al reutilizar.
No modifica los textos de los requisitos ni envía etiquetas al LLM.

Uso:
    py preparar_promise.py
    py preparar_promise.py --archivo datos/promise_nfr_original.arff
    py preparar_promise.py --lote 10
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

URL_ORIGEN = (
    "https://raw.githubusercontent.com/AleksandarMitrevski/"
    "se-requirements-classification/master/"
    "0-datasets/tera-PROMISE%20NFR/nfr.arff"
)
ETIQUETAS = {"F", "A", "L", "LF", "MN", "O", "PE", "SC", "SE", "US", "FT", "PO"}
CATEGORIAS = {
    "F": "funcional",
    "A": "disponibilidad",
    "L": "legal",
    "LF": "aspecto",
    "MN": "mantenibilidad",
    "O": "operabilidad",
    "PE": "rendimiento",
    "SC": "escalabilidad",
    "SE": "seguridad",
    "US": "usabilidad",
    "FT": "tolerancia a fallos",
    "PO": "portabilidad",
}


def leer_arff(contenido: str) -> list[dict[str, str]]:
    """Lee las tres columnas originales (ProjectID, RequirementText, class).

    El último campo es una etiqueta sin comas, por lo que se separa desde la derecha;
    esto preserva las comas que puedan aparecer en RequirementText.
    """
    registros = []
    en_datos = False
    for numero_linea, linea in enumerate(contenido.splitlines(), 1):
        linea = linea.strip()
        if not linea or linea.startswith("%"):
            continue
        if not en_datos:
            if linea.lower() == "@data":
                en_datos = True
            continue
        try:
            proyecto, resto = linea.split(",", 1)
            texto, etiqueta = resto.rsplit(",", 1)
        except ValueError as exc:
            raise ValueError(f"Fila ARFF inválida en línea {numero_linea}") from exc
        proyecto = proyecto.strip().strip("'\"")
        etiqueta = etiqueta.strip()
        texto = texto.strip()
        if len(texto) >= 2 and texto[0] == texto[-1] and texto[0] in ("'", '"'):
            texto = texto[1:-1]
        # En Weka las comillas interiores pueden aparecer escapadas.
        texto = texto.replace("\\'", "'").replace('\\"', '"')
        if etiqueta not in ETIQUETAS:
            raise ValueError(f"Etiqueta desconocida en línea {numero_linea}: {etiqueta!r}")
        if not texto:
            raise ValueError(f"Texto vacío en línea {numero_linea}")
        registros.append({
            "proyecto": proyecto,
            "texto": texto,
            "etiqueta": etiqueta,
        })
    if not en_datos:
        raise ValueError("No se encontró la sección @DATA del archivo ARFF")
    return registros


def preparar(registros: list[dict[str, str]], destino: Path, lote: int,
             verificar_original: bool = True) -> dict:
    if lote <= 0:
        raise ValueError("El tamaño del lote debe ser positivo")
    conteo = Counter(r["etiqueta"] for r in registros)
    if verificar_original and (len(registros) != 625 or conteo["F"] != 255):
        raise ValueError(
            f"El fichero no parece ser PROMISE NFR original: {len(registros)} filas, "
            f"{conteo['F']} funcionales (se esperaban 625 y 255)"
        )

    # Preservar el orden del archivo dentro de cada proyecto; nunca mezclar proyectos
    # en el mismo lote, para evitar relaciones ficticias entre proyectos diferentes.
    por_proyecto = defaultdict(list)
    for indice, r in enumerate(registros, 1):
        por_proyecto[r["proyecto"]].append((indice, r))

    carpeta_entrada = destino / "entradas"
    carpeta_referencia = destino / "referencias"
    carpeta_entrada.mkdir(parents=True, exist_ok=True)
    carpeta_referencia.mkdir(parents=True, exist_ok=True)

    filas_ref = []
    lotes = []
    for proyecto, requisitos in por_proyecto.items():
        for inicio in range(0, len(requisitos), lote):
            elementos = requisitos[inicio:inicio + lote]
            nombre = f"promise_p{int(proyecto):02d}_lote_{inicio // lote + 1:03d}"
            ruta = carpeta_entrada / f"{nombre}.txt"
            lineas = []
            for posicion, (indice_global, r) in enumerate(elementos, 1):
                id_local = f"R{posicion}"
                lineas.append(f"{id_local}: {r['texto']}")
                filas_ref.append({
                    "caso": nombre,
                    "proyecto": proyecto,
                    "id_requisito": id_local,
                    "indice_original": indice_global,
                    "etiqueta_promise": r["etiqueta"],
                    "tipo_esperado": "funcional" if r["etiqueta"] == "F" else "no funcional",
                    "categoria_esperada": "" if r["etiqueta"] == "F" else CATEGORIAS[r["etiqueta"]],
                    "texto_original": r["texto"],
                })
            ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
            lotes.append({"caso": nombre, "proyecto": proyecto, "cantidad": len(elementos)})

    ruta_ref = carpeta_referencia / "etiquetas_promise.csv"
    campos = ["caso", "proyecto", "id_requisito", "indice_original",
              "etiqueta_promise", "tipo_esperado", "categoria_esperada", "texto_original"]
    with ruta_ref.open("w", encoding="utf-8-sig", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(filas_ref)

    resumen = {
        "fuente": "tera-PROMISE NFR / Cleland-Huang (2007)",
        "fuente_url": URL_ORIGEN,
        "licencia": "CC BY-SA 3.0 (según cabecera ARFF)",
        "total_requisitos": len(registros),
        "total_lotes": len(lotes),
        "tamano_maximo_lote": lote,
        "agrupacion": "sin mezclar proyectos, orden original",
        "conteo_etiquetas": dict(sorted(conteo.items())),
        "lotes": lotes,
        "advertencia": "No copiar referencias/etiquetas en los prompts: solo entradas/*.txt",
    }
    (destino / "resumen.json").write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return resumen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archivo", type=Path, help="ARFF original local; si se omite, se descarga")
    parser.add_argument("--destino", type=Path, default=Path("datos/evaluacion_promise"))
    parser.add_argument("--lote", type=int, default=10, help="Requisitos máximos por lote (por defecto 10)")
    args = parser.parse_args()

    if args.archivo:
        contenido_bytes = args.archivo.read_bytes()
        fuente = str(args.archivo)
    else:
        print("Descargando PROMISE NFR original desde GitHub...")
        try:
            with urlopen(URL_ORIGEN, timeout=30) as respuesta:
                contenido_bytes = respuesta.read()
        except Exception as exc:
            raise SystemExit(
                f"No se pudo descargar el fichero: {exc}\n"
                "Descárgalo manualmente desde el enlace de la cabecera y ejecuta "
                "py preparar_promise.py --archivo ruta/al/nfr.arff"
            )
        fuente = URL_ORIGEN

    contenido = contenido_bytes.decode("utf-8-sig", errors="replace")
    registros = leer_arff(contenido)
    resumen = preparar(registros, args.destino, args.lote)
    resumen["sha256_archivo_origen"] = hashlib.sha256(contenido_bytes).hexdigest()
    resumen["origen_usado"] = fuente
    (args.destino / "resumen.json").write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Preparación correcta: {resumen['total_requisitos']} requisitos en {resumen['total_lotes']} lotes")
    print(f"Entradas: {args.destino / 'entradas'}")
    print(f"Referencias (NO enviar a Ollama): {args.destino / 'referencias' / 'etiquetas_promise.csv'}")
    print(f"Resumen: {args.destino / 'resumen.json'}")


if __name__ == "__main__":
    main()
