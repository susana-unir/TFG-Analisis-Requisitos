import csv
from pathlib import Path
from preparar_promise import leer_arff, preparar

EJEMPLO = '''@RELATION nfr
@ATTRIBUTE ProjectID {1,2}
@ATTRIBUTE RequirementText string
@ATTRIBUTE class {F,PE,US}
@DATA
1,'The system shall allow users to log in.',F
1,'The system shall respond in less than 2 seconds, on average.',PE
2,'The interface shall be easy to use.',US
'''


def test_leer_arff_preserva_comas():
    r = leer_arff(EJEMPLO)
    assert len(r) == 3
    assert r[1]['texto'] == 'The system shall respond in less than 2 seconds, on average.'
    assert [x['etiqueta'] for x in r] == ['F', 'PE', 'US']


def test_preparar_separa_proyectos_y_etiquetas(tmp_path):
    resumen = preparar(leer_arff(EJEMPLO), tmp_path, lote=10, verificar_original=False)
    assert resumen['total_lotes'] == 2
    entradas = list((tmp_path / 'entradas').glob('*.txt'))
    assert len(entradas) == 2
    assert all('PE' not in p.read_text(encoding='utf-8') for p in entradas)
    with (tmp_path / 'referencias' / 'etiquetas_promise.csv').open(encoding='utf-8-sig') as f:
        filas = list(csv.DictReader(f))
    assert len(filas) == 3
    assert filas[1]['categoria_esperada'] == 'rendimiento'
    assert filas[0]['id_requisito'] == 'R1'
    assert filas[2]['id_requisito'] == 'R1'


def test_tamano_maximo_lote(tmp_path):
    r = leer_arff(EJEMPLO)
    resumen = preparar(r, tmp_path, lote=1, verificar_original=False)
    assert resumen['total_lotes'] == 3
