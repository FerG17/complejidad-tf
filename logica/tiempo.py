"""
Tiempo estimado para completar una ruta.

El costo de A* esta en metros equivalentes (con penalizaciones por escaleras y ascensores), asi que no sirve
dividirlo entre una velocidad. Aqui se recorre la ruta tramo por tramo y se suma un tiempo segun el tipo de arista:

* pasillo, peatonal, pasaje, rampa: distancia real 3D / velocidad
* puerta:        distancia / velocidad + T_PUERTA
* escalera:      T_ESCALERA_PISO por piso de desnivel
* escalera_ext:  distancia / velocidad * F_ESCALERA_EXT
* ascensor:      T_ASCENSOR_PISO por piso, + T_ASCENSOR_ESPERA una sola vez por cada abordaje
"""
from modelo.config import (ALTO_PISO, F_ESCALERA_EXT, T_ASCENSOR_ESPERA, T_ASCENSOR_PISO, T_ESCALERA_PISO,
                           T_PUERTA, VEL_ACCESIBLE, VEL_CAMINAR)


def _tipo_arista(G, a, b, solo_acc):
    """Tipo de la arista a-b que usaria A* (la de menor peso si hay varias)."""
    mejor = None
    for v, w, tipo, acc in G.adj[a]:
        if v == b and (acc or not solo_acc) and (mejor is None or w < mejor[0]):
            mejor = (w, tipo)
    return mejor[1] if mejor else "pasillo"


def tiempo_ruta(G, ruta, solo_acc=True):
    """-> dict(total, caminar, escaleras, ascensor) en segundos."""
    vel = VEL_ACCESIBLE if solo_acc else VEL_CAMINAR
    t = dict(caminar=0.0, escaleras=0.0, ascensor=0.0)
    en_ascensor = False
    for a, b in zip(ruta or [], (ruta or [])[1:]):
        tipo = _tipo_arista(G, a, b, solo_acc)
        d = G.d3(a, b)
        pisos = abs(G.nodos[a]["z"] - G.nodos[b]["z"]) / ALTO_PISO
        if tipo == "ascensor":
            if not en_ascensor:
                t["ascensor"] += T_ASCENSOR_ESPERA
            t["ascensor"] += T_ASCENSOR_PISO * max(pisos, 1.0)
        elif tipo == "escalera":
            t["escaleras"] += T_ESCALERA_PISO * max(pisos, 1.0)
        elif tipo == "escalera_ext":
            t["escaleras"] += d / vel * F_ESCALERA_EXT
        else:
            t["caminar"] += d / vel + (T_PUERTA if tipo == "puerta" else 0.0)
        en_ascensor = tipo == "ascensor"
    t["total"] = sum(t.values())
    return t


def formato(seg):
    """123.4 -> '2 min 03 s'"""
    seg = int(round(seg))
    m, s = divmod(seg, 60)
    return f"{m} min {s:02d} s" if m else f"{s} s"


def texto(t):
    partes = [f"caminar {formato(t['caminar'])}"]
    if t["escaleras"]:
        partes.append(f"escaleras {formato(t['escaleras'])}")
    if t["ascensor"]:
        partes.append(f"ascensor {formato(t['ascensor'])}")
    return f"{formato(t['total'])} ({', '.join(partes)})"
