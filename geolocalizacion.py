"""Lógica de ubicación con Geopy: dirección del punto y parada más cercana."""

from geopy.distance import geodesic
from geopy.exc import GeopyError
from geopy.geocoders import Nominatim

import database

DISTANCIA_MAXIMA_METROS = 15

# Antes de medir distancias filtramos en la base un cuadrado de ~55 m alrededor
# del punto (0.0005 grados de latitud son unos 55 metros).
MARGEN_GRADOS = 0.0005

# Nominatim (OpenStreetMap) pide un user_agent propio y como máximo 1 consulta por segundo.
geolocalizador = Nominatim(user_agent="problem_colec_api", timeout=5)


def _a_entero(valor):
    """Convierte '1745' en 1745. Si viene algo como '1745-1751' se queda con el primer número."""
    if valor is None:
        return None
    numero = ""
    for caracter in str(valor):
        if not caracter.isdigit():
            break
        numero += caracter
    return int(numero) if numero else None


def obtener_calle_y_altura(latitud, longitud):
    """Geocodificación inversa: de coordenadas a calle y altura.
    Si Nominatim no responde o no encuentra nada, devuelve (None, None)."""
    try:
        resultado = geolocalizador.reverse(
            (latitud, longitud), exactly_one=True, language="es", addressdetails=True
        )
    except GeopyError:
        return None, None

    if resultado is None:
        return None, None

    direccion = resultado.raw.get("address", {})
    calle = direccion.get("road") or direccion.get("pedestrian") or direccion.get("footway")
    altura = _a_entero(direccion.get("house_number"))
    return calle, altura


def buscar_parada_cercana(latitud, longitud):
    """Devuelve la parada más cercana si está a 15 metros o menos; si no, None."""
    punto = (latitud, longitud)
    mas_cercana = None

    for parada in database.paradas_en_zona(latitud, longitud, MARGEN_GRADOS):
        distancia = geodesic(punto, (parada["latitud"], parada["longitud"])).meters
        if distancia <= DISTANCIA_MAXIMA_METROS and (
            mas_cercana is None or distancia < mas_cercana["distancia_metros"]
        ):
            mas_cercana = {**parada, "distancia_metros": round(distancia, 1)}

    return mas_cercana
