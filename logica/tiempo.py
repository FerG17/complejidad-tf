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


def arista(G, a, b, solo_acc=True):
    """Arista a-b que usaria A* (la de menor peso si hay varias): dict(w, tipo, acc, nota) o None."""
    idx = getattr(G, "_indice_aristas", None)
    if idx is None or idx[0] != len(G.aristas):
        d = {}
        for e in G.aristas:
            d.setdefault(frozenset((e["a"], e["b"])), []).append(e)
        G._indice_aristas = idx = (len(G.aristas), d)
    cand = [e for e in idx[1].get(frozenset((a, b)), []) if e["acc"] or not solo_acc]
    return min(cand, key=lambda e: e["w"]) if cand else None


def tiempo_tramo(G, a, b, tipo, solo_acc=True, en_ascensor=False):
    """-> (categoria, segundos) de un tramo. categoria: 'caminar' | 'escaleras' | 'ascensor'.
    en_ascensor: True si el tramo anterior tambien fue de ascensor (no se vuelve a contar la espera)."""
    vel = VEL_ACCESIBLE if solo_acc else VEL_CAMINAR
    d = G.d3(a, b)
    pisos = max(abs(G.nodos[a]["z"] - G.nodos[b]["z"]) / ALTO_PISO, 1.0)
    if tipo == "ascensor":
        return "ascensor", T_ASCENSOR_PISO * pisos + (0.0 if en_ascensor else T_ASCENSOR_ESPERA)
    if tipo == "escalera":
        return "escaleras", T_ESCALERA_PISO * pisos
    if tipo == "escalera_ext":
        return "escaleras", d / vel * F_ESCALERA_EXT
    return "caminar", d / vel + (T_PUERTA if tipo == "puerta" else 0.0)


def tiempo_ruta(G, ruta, solo_acc=True):
    """-> dict(total, caminar, escaleras, ascensor) en segundos."""
    t = dict(caminar=0.0, escaleras=0.0, ascensor=0.0)
    previo = None
    for a, b in zip(ruta or [], (ruta or [])[1:]):
        e = arista(G, a, b, solo_acc)
        tipo = e["tipo"] if e else "pasillo"
        cat, seg = tiempo_tramo(G, a, b, tipo, solo_acc, previo == "ascensor")
        t[cat] += seg
        previo = tipo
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
