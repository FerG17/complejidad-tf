"""Tiempo estimado de recorrido (logica/tiempo.py), su coherencia con el simulador y el reporte HTML."""
import base64
import re

import pytest

from logica import algoritmos as alg
from logica import reporte, tiempo
from logica.simulador import Simulador
from modelo.config import T_ASCENSOR_ESPERA, VEL_ACCESIBLE, VEL_CAMINAR

ORIGEN = "E_SUR"        # Entrada Av. Alonso de Molina
CUB_54 = "I7_Z20"
E_41 = "E4_rp03"
PNG_1X1 = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def _simular(G, destino, barrera=False, solo_acc=True):
    sim = Simulador(G)
    sim.solo_acc = solo_acc
    sim.origen, sim.destino = ORIGEN, destino
    sim.iniciar()
    con_barrera = False
    for _ in range(20000):
        if sim.estado == "llego":
            break
        sim.tick()
        if barrera and not con_barrera and sim.estado == "caminando" and sim.walker_i >= 5:
            sim.barrera_tramo()
            con_barrera = True
    assert sim.estado == "llego"
    assert sim.recalculos == (1 if barrera else 0)
    return sim


def _total_del_reporte(html):
    return re.search(r"<span>Tiempo estimado</span><b>([^<]+)</b>", html).group(1)


def _cadena_de_pasillo(G, n=6):
    """Nodos consecutivos unidos por aristas de pasillo accesibles, sin repetir."""
    for ini in G.nodos:
        cadena = [ini]
        while len(cadena) < n:
            sig = [v for v, w, tipo, acc in G.adj[cadena[-1]] if tipo == "pasillo" and acc and v not in cadena]
            if not sig:
                break
            cadena.append(sig[0])
        if len(cadena) == n:
            return cadena
    raise AssertionError("el grafo no tiene una cadena de pasillos")


def test_ruta_solo_por_pasillo_usa_distancia_sobre_velocidad(G):
    cadena = _cadena_de_pasillo(G)
    largo = sum(G.d3(a, b) for a, b in zip(cadena, cadena[1:]))
    acc = tiempo.tiempo_ruta(G, cadena, solo_acc=True)
    normal = tiempo.tiempo_ruta(G, cadena, solo_acc=False)
    assert acc["escaleras"] == acc["ascensor"] == 0
    assert acc["caminar"] == pytest.approx(largo / VEL_ACCESIBLE)
    assert normal["caminar"] == pytest.approx(largo / VEL_CAMINAR)
    assert acc["total"] > normal["total"]


def test_ruta_con_ascensor_cuenta_espera_una_vez(G):
    ruta, _, _ = alg.astar(G, ORIGEN, E_41, solo_acc=True)
    t = tiempo.tiempo_ruta(G, ruta, solo_acc=True)
    assert t["escaleras"] == 0
    assert t["ascensor"] >= T_ASCENSOR_ESPERA
    assert t["total"] == pytest.approx(t["caminar"] + t["ascensor"])


def test_valores_de_referencia_a_e41(G):
    acc, _, _ = alg.astar(G, ORIGEN, E_41, solo_acc=True)
    libre, _, _ = alg.astar(G, ORIGEN, E_41, solo_acc=False)
    assert tiempo.formato(tiempo.tiempo_ruta(G, acc, True)["total"]) == "4 min 52 s"
    assert tiempo.formato(tiempo.tiempo_ruta(G, libre, False)["total"]) == "2 min 30 s"


def test_formato_de_tiempo():
    assert tiempo.formato(45) == "45 s"
    assert tiempo.formato(123.4) == "2 min 03 s"


def test_etiqueta_y_reporte_coinciden_sin_barrera(G):
    sim = _simular(G, CUB_54)
    html = reporte.generar_html(G, sim, PNG_1X1)
    assert _total_del_reporte(html) == tiempo.formato(sim.tiempo["total"])
    assert sim.tiempo["total"] == pytest.approx(tiempo.tiempo_ruta(G, sim.recorrido, sim.acc_ruta)["total"])


def test_etiqueta_y_reporte_coinciden_con_barrera_y_recalculo(G):
    sim = _simular(G, CUB_54, barrera=True)
    html = reporte.generar_html(G, sim, PNG_1X1)
    assert _total_del_reporte(html) == tiempo.formato(sim.tiempo["total"])
    assert sim.tiempo["total"] == pytest.approx(tiempo.tiempo_ruta(G, sim.recorrido, sim.acc_ruta)["total"])


def test_reporte_incluye_todas_las_secciones(G):
    sim = _simular(G, CUB_54, barrera=True)
    html = reporte.generar_html(G, sim, PNG_1X1)
    for texto in ("Distancia recorrida", "Tiempo estimado", "Ruta recorrida", "Incidencias durante el recorrido",
                  "Zonas no accesibles", "se recalculó 1 vez", "Todos los tramos de la ruta son accesibles",
                  "data:image/png;base64,"):
        assert texto in html, texto
    assert f"{sim.distancia_recorrida():.0f} m" in html
    assert len(reporte.pasos(G, sim.recorrido, sim.acc_ruta)) >= 2


def test_reporte_sin_captura_y_con_escaleras_marca_tramos_no_accesibles(G):
    sim = _simular(G, "A5_rp01", solo_acc=False)
    html = reporte.generar_html(G, sim)
    assert "data:image/png" not in html
    assert "tramo(s) no accesible(s)" in html
