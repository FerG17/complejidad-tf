"""
Reporte HTML de un recorrido terminado: ruta paso a paso, distancia, tiempo, incidencias (barreras y ascensores
fuera de servicio) y zonas no accesibles. Es un solo archivo: la captura de la ventana va incrustada en base64.

No depende de Qt (se puede probar sin pantalla): la ventana solo le pasa los bytes PNG de la captura.
"""
import base64
import html
from datetime import datetime

from logica import ascensores
from logica import tiempo


def _pab_nombre(p):
    return "Biblioteca" if p == "I" else f"Pabellón {p}"


def _clave(G, a, b, tipo):
    """Agrupa tramos consecutivos del mismo tipo y lugar en un solo paso."""
    na, nb = G.nodos[a], G.nodos[b]
    if tipo in ("ascensor", "escalera"):
        return (tipo, na["pab"] or nb["pab"], None)
    if tipo in ("rampa", "escalera_ext"):
        return (tipo, "", None)
    lado = nb if nb["pab"] else na          # una puerta exterior-pabellon cuenta como parte del pabellon
    return ("caminar", lado["pab"], lado["piso"] if lado["pab"] else None)


def _descripcion(G, clave, nodos):
    tipo, pab, piso = clave
    p0, p1 = G.nodos[nodos[0]]["piso"], G.nodos[nodos[-1]]["piso"]
    if tipo == "ascensor":
        nom = G.nodos[nodos[0]]["etiqueta"] or "Ascensor"
        if nom == "Ascensor" and pab:
            nom = f"Ascensor de {_pab_nombre(pab)}"
        return f"Tomar {nom} del piso {p0} al {p1}" if pab else nom
    if tipo == "escalera":
        verbo = "Subir" if p1 > p0 else "Bajar"
        return f"{verbo} por escalera ({_pab_nombre(pab)}) del piso {p0} al {p1}"
    if tipo == "rampa":
        return "Rampa"
    if tipo == "escalera_ext":
        return "Escaleras exteriores"
    if not pab:
        return "Caminar por el exterior del campus"
    return f"Recorrer {_pab_nombre(pab)}, piso {piso}"


def pasos(G, ruta, solo_acc=True):
    """Agrupa la ruta en pasos legibles. -> lista de dict(desc, desde, hasta, dist, seg, accesible, notas)."""
    out = []
    previo = None
    for a, b in zip(ruta, ruta[1:]):
        e = tiempo.arista(G, a, b, solo_acc) or dict(tipo="pasillo", acc=True, nota="")
        _, seg = tiempo.tiempo_tramo(G, a, b, e["tipo"], solo_acc, previo == "ascensor")
        previo = e["tipo"]
        k = _clave(G, a, b, e["tipo"])
        if not out or out[-1]["clave"] != k:
            out.append(dict(clave=k, nodos=[a], dist=0.0, seg=0.0, accesible=True, notas=[]))
        p = out[-1]
        p["nodos"].append(b)
        p["dist"] += G.d3(a, b)
        p["seg"] += seg
        if not e["acc"]:
            p["accesible"] = False
            if e["nota"] and e["nota"] not in p["notas"]:
                p["notas"].append(e["nota"])
    for p in out:
        p["desc"] = _descripcion(G, p["clave"], p["nodos"])
        p["desde"] = G.nodos[p["nodos"][0]]["nombre"]
        p["hasta"] = G.nodos[p["nodos"][-1]]["nombre"]
    return out


def _motivo(G, a, b, e):
    if e["nota"]:
        return e["nota"]
    if e["tipo"] == "escalera":
        return "Escalera: no apta para silla de ruedas"
    if e["tipo"] == "puerta":
        pu = G.nodos[a] if G.nodos[a]["tipo"] == "puerta" else G.nodos[b]
        if pu.get("escalon"):
            return "Puerta con escalón"
        if pu.get("ancho_m"):
            return f"Puerta angosta ({pu['ancho_m']:.2f} m)"
    return f"Tramo de tipo {e['tipo']} no accesible"


def tramos_no_accesibles(G, ruta, solo_acc):
    """Tramos de la ruta que no son accesibles (solo puede haber si se camino con escaleras)."""
    res = []
    for a, b in zip(ruta, ruta[1:]):
        e = tiempo.arista(G, a, b, solo_acc)
        if e and not e["acc"]:
            res.append(dict(desde=G.nodos[a]["nombre"], hasta=G.nodos[b]["nombre"], motivo=_motivo(G, a, b, e)))
    return res


def pisos_inaccesibles(G, sim):
    """-> (permanentes, por_ascensores): {pabellon: [pisos]} sin ruta accesible desde el origen."""
    base = ascensores.pisos_sin_acceso(G, (), origen=sim.origen)
    actual = ascensores.pisos_sin_acceso(G, sim.fuera, origen=sim.origen)
    extra = {p: [x for x in v if x not in base.get(p, [])] for p, v in actual.items()}
    return base, {p: v for p, v in extra.items() if v}


# ------------------------------------------------------------------------------------------------ HTML

CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f4f5f7;color:#1c1f24;font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1000px;margin:0 auto;padding:32px 20px 60px}
h1{font-size:26px;margin:0 0 4px}
h2{font-size:18px;margin:36px 0 12px;padding-bottom:6px;border-bottom:2px solid #dfe3e8}
.sub{color:#5b6470;margin:0 0 24px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.kpi{background:#fff;border:1px solid #dfe3e8;border-radius:10px;padding:14px 16px}
.kpi b{display:block;font-size:24px;font-variant-numeric:tabular-nums}
.kpi span{color:#5b6470;font-size:13px}
dl{display:grid;grid-template-columns:max-content 1fr;gap:4px 18px;margin:16px 0 0;background:#fff;
   border:1px solid #dfe3e8;border-radius:10px;padding:14px 16px}
dt{color:#5b6470}dd{margin:0}
.tabla{overflow-x:auto;background:#fff;border:1px solid #dfe3e8;border-radius:10px}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #eceff2;vertical-align:top}
th{background:#f8f9fb;color:#5b6470;font-weight:600;white-space:nowrap}
tr:last-child td{border-bottom:none}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.ok{color:#1d7a46;font-weight:600}.no{color:#b42318;font-weight:600}
.nota{color:#b42318;font-size:13px}
.aviso{background:#fff;border:1px solid #dfe3e8;border-left:4px solid #1d7a46;border-radius:8px;padding:12px 16px}
.aviso.mal{border-left-color:#b42318}
ul{margin:8px 0;padding-left:22px}
img{max-width:100%;border:1px solid #dfe3e8;border-radius:10px;display:block}
footer{margin-top:40px;color:#8a929c;font-size:12px}
@media print{body{background:#fff}main{padding:0}.kpi,dl,.tabla,.aviso{break-inside:avoid}}
"""


def _e(s):
    return html.escape(str(s))


def _lista_pisos(d):
    if not d:
        return ""
    filas = "".join(f"<tr><td>{_e(_pab_nombre(p))}</td><td>{_e(ascensores.texto_pisos({p: v}).split(' ', 1)[1])}</td></tr>"
                    for p, v in sorted(d.items()))
    return f'<div class="tabla"><table><tr><th>Lugar</th><th>Pisos sin ruta accesible</th></tr>{filas}</table></div>'


def generar_html(G, sim, captura_png=None):
    N = G.nodos
    ruta = sim.recorrido
    acc = sim.acc_ruta   # modo con el que se camino, no el estado actual del checkbox
    t = tiempo.tiempo_ruta(G, ruta, acc)
    dist = sim.distancia_recorrida()
    ps = pasos(G, ruta, acc)
    no_acc = tramos_no_accesibles(G, ruta, acc)
    permanentes, por_asc = pisos_inaccesibles(G, sim)
    modo = "Solo rutas accesibles" if acc else "Todas las rutas (con escaleras)"
    pabs = []
    for n in ruta:
        p = N[n]["pab"]
        if p and p not in pabs:
            pabs.append(p)
    ahora = datetime.now()

    h = [f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reporte de recorrido</title><style>{CSS}</style></head><body><main>
<h1>Reporte de recorrido</h1>
<p class="sub">{_e(N[sim.origen]['nombre'])} &rarr; {_e(N[sim.destino]['nombre'])} &middot;
{ahora.strftime('%d/%m/%Y %H:%M')}</p>
<div class="kpis">
<div class="kpi"><span>Distancia recorrida</span><b>{dist:.0f} m</b></div>
<div class="kpi"><span>Tiempo estimado</span><b>{_e(tiempo.formato(t['total']))}</b></div>
<div class="kpi"><span>Pasos</span><b>{len(ps)}</b></div>
<div class="kpi"><span>Recálculos por incidencias</span><b>{sim.recalculos}</b></div>
</div>
<dl>
<dt>Origen</dt><dd>{_e(N[sim.origen]['nombre'])}</dd>
<dt>Destino</dt><dd>{_e(N[sim.destino]['nombre'])}</dd>
<dt>Modo</dt><dd>{_e(modo)}</dd>
<dt>Lugares visitados</dt><dd>{_e(', '.join(_pab_nombre(p) for p in pabs) or 'Solo exterior')}</dd>
<dt>Desglose del tiempo</dt><dd>Caminando {_e(tiempo.formato(t['caminar']))}"""
         + (f" &middot; escaleras {_e(tiempo.formato(t['escaleras']))}" if t["escaleras"] else "")
         + (f" &middot; ascensor {_e(tiempo.formato(t['ascensor']))}" if t["ascensor"] else "")
         + "</dd></dl>"]

    h.append("<h2>Ruta recorrida</h2><div class=\"tabla\"><table><tr><th>#</th><th>Paso</th><th>Desde</th>"
             "<th>Hasta</th><th>Distancia</th><th>Tiempo</th><th>Accesible</th></tr>")
    for i, p in enumerate(ps, 1):
        notas = "".join(f'<div class="nota">{_e(x)}</div>' for x in p["notas"])
        acc = '<span class="ok">Sí</span>' if p["accesible"] else '<span class="no">No</span>'
        h.append(f"<tr><td class=\"n\">{i}</td><td>{_e(p['desc'])}{notas}</td><td>{_e(p['desde'])}</td>"
                 f"<td>{_e(p['hasta'])}</td><td class=\"n\">{p['dist']:.0f} m</td>"
                 f"<td class=\"n\">{_e(tiempo.formato(p['seg']))}</td><td>{acc}</td></tr>")
    h.append(f"<tr><th></th><th>Total</th><th></th><th></th><th class=\"n\">{dist:.0f} m</th>"
             f"<th class=\"n\">{_e(tiempo.formato(t['total']))}</th><th></th></tr></table></div>")

    h.append("<h2>Incidencias durante el recorrido</h2>")
    inc = [f"Barrera entre <b>{_e(N[a]['nombre'])}</b> y <b>{_e(N[b]['nombre'])}</b>" for a, b in sim.aristas_bloq]
    inc += [f"Ascensor fuera de servicio: <b>{_e(x)}</b>" for x in sim.nombres_fuera()]
    if inc:
        n = sim.recalculos
        recalc = ("La ruta actual no se vio afectada: no hizo falta recalcular." if n == 0 else
                  f"La ruta se recalculó {n} {'vez' if n == 1 else 'veces'}.")
        h.append(f'<div class="aviso mal"><ul>{"".join(f"<li>{x}</li>" for x in inc)}</ul>{recalc}</div>')
    else:
        h.append('<div class="aviso">Sin incidencias: no hubo barreras ni ascensores fuera de servicio.</div>')

    h.append("<h2>Zonas no accesibles</h2><h3>En la ruta recorrida</h3>")
    if no_acc:
        filas = "".join(f"<tr><td>{_e(x['desde'])}</td><td>{_e(x['hasta'])}</td><td class=\"nota\">{_e(x['motivo'])}</td></tr>"
                        for x in no_acc)
        h.append(f'<div class="aviso mal">La ruta usa {len(no_acc)} tramo(s) no accesible(s) para silla de ruedas.</div>'
                 f'<div class="tabla" style="margin-top:10px"><table><tr><th>Desde</th><th>Hasta</th><th>Motivo</th>'
                 f"</tr>{filas}</table></div>")
    else:
        h.append('<div class="aviso">Todos los tramos de la ruta son accesibles.</div>')
    h.append("<h3>Pisos sin ruta accesible desde el origen</h3>")
    if permanentes:
        h.append("<p>Por la infraestructura del campus (no tienen ascensor ni conexión plana con otro pabellón):</p>"
                 + _lista_pisos(permanentes))
    if por_asc:
        h.append("<p>Además, por los ascensores fuera de servicio:</p>" + _lista_pisos(por_asc))
    if not permanentes and not por_asc:
        h.append('<div class="aviso">Todos los pisos tienen ruta accesible.</div>')

    if captura_png:
        b64 = base64.b64encode(captura_png).decode()
        h.append(f'<h2>Captura del recorrido</h2><img alt="Captura de la ventana con la ruta" '
                 f'src="data:image/png;base64,{b64}">')

    h.append(f"<footer>Generado el {ahora.strftime('%d/%m/%Y a las %H:%M:%S')}. El tiempo es una estimación según el "
             "tipo de cada tramo (velocidad al caminar, escaleras, espera y viaje en ascensor).</footer></main></body></html>")
    return "\n".join(h)
