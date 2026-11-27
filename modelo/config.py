"""Constantes del modelo del campus y rutas del proyecto."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
PLANO = DATOS / "plano.png"
CAPTURAS = RAIZ / "capturas"
REPORTES = RAIZ / "reportes"   # carpeta sugerida al guardar reportes HTML (ignorada por git)

ESCALA = 0.275        # metros por pixel del plano
ALTO_PISO = 3.5       # metros entre pisos
ESPACIADO = 1.5       # metros entre nodos consecutivos de un pasillo
COSTO_ESCALERA = 3.0  # una escalera cuesta 3x el desnivel (esfuerzo)
COSTO_ASCENSOR = 8.0  # penalizacion fija por esperar/usar el ascensor (en metros equivalentes)

# Tiempo estimado de recorrido (solo informativo: A* sigue minimizando metros equivalentes)
VEL_CAMINAR = 1.2        # m/s, persona caminando (modo con escaleras)
VEL_ACCESIBLE = 0.85     # m/s, silla de ruedas / movilidad reducida (modo solo accesible)
T_ESCALERA_PISO = 15.0   # s por piso subido o bajado por escalera
F_ESCALERA_EXT = 1.5     # las escaleras exteriores se recorren 1.5x mas lento que caminar
T_ASCENSOR_ESPERA = 35.0 # s de espera cada vez que se aborda un ascensor
T_ASCENSOR_PISO = 4.0    # s por piso recorrido en ascensor
T_PUERTA = 2.0           # s extra por cada puerta cruzada

BASE_Z = {p: 0.0 for p in "ABCDEFGHIJKL"}   # el campus tiene pendiente: todos parten de z = 0
