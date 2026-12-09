"""Carga paradas en la base de datos.

Usos:
  1) Cargar paradas desde un CSV (linea,calle,altura,avenida_cruce,latitud,longitud):
       python cargar_paradas.py paradas_91.csv

  2) Ver qué campos trae el GeoJSON del Gobierno de la Ciudad:
       python cargar_paradas.py paradas-de-colectivo.geojson --campos

  3) Sacar del GeoJSON las paradas de una línea y pasarlas a un CSV para completar:
       python cargar_paradas.py paradas-de-colectivo.geojson --linea 91 --exportar paradas_91_dataset.csv
"""

import argparse
import csv
import json
import re
import sys

import database

COLUMNAS_CSV = ["linea", "calle", "altura", "avenida_cruce", "latitud", "longitud"]

# Nombres posibles de los campos en el GeoJSON (se busca el primero que exista).
CAMPOS_CALLE = ["calle", "nombre_calle", "street", "stop_name", "direccion", "dirección"]
CAMPOS_ALTURA = ["altura", "numero", "número", "num", "nro", "altura_par"]


# ---------- CSV -> base de datos ----------

def cargar_csv(ruta_csv):
    database.crear_tablas()
    insertadas = repetidas = salteadas = 0

    with open(ruta_csv, newline="", encoding="utf-8") as archivo:
        for numero_fila, fila in enumerate(csv.DictReader(archivo), start=2):
            if not fila.get("latitud") or not fila.get("longitud") or not fila.get("calle"):
                print(f"Fila {numero_fila}: falta calle, latitud o longitud, la salteo")
                salteadas += 1
                continue

            nueva = database.insertar_parada(
                linea=fila["linea"].strip(),
                calle=fila["calle"].strip(),
                altura=int(fila["altura"]) if fila.get("altura") else None,
                avenida_cruce=(fila.get("avenida_cruce") or "").strip() or None,
                latitud=float(fila["latitud"].replace(",", ".")),
                longitud=float(fila["longitud"].replace(",", ".")),
            )
            if nueva:
                insertadas += 1
            else:
                repetidas += 1

    print(f"Insertadas: {insertadas} | Ya estaban: {repetidas} | Salteadas: {salteadas}")
    print(f"Total de paradas en la base: {database.contar_paradas()}")


# ---------- GeoJSON -> CSV ----------

def leer_geojson(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return json.load(archivo)["features"]


def mostrar_campos(features):
    print(f"El archivo tiene {len(features)} paradas. Campos de la primera:")
    for clave, valor in features[0]["properties"].items():
        print(f"  {clave}: {valor!r}")
    print(f"  geometría: {features[0]['geometry']}")


def _es_campo_de_linea(clave):
    clave = clave.lower()
    return any(p in clave for p in ("linea", "línea", "line", "route")) or re.fullmatch(r"l\d+", clave)


def _tiene_linea(propiedades, linea, campo_linea):
    claves = [campo_linea] if campo_linea else [c for c in propiedades if _es_campo_de_linea(c)]
    for clave in claves:
        tokens = re.split(r"[^0-9A-Za-z]+", str(propiedades.get(clave, "")))
        if linea in tokens:
            return True
    return False


def _primer_campo(propiedades, candidatos):
    minusculas = {clave.lower(): valor for clave, valor in propiedades.items()}
    for candidato in candidatos:
        if minusculas.get(candidato) not in (None, ""):
            return str(minusculas[candidato]).strip()
    return ""


def exportar_linea(features, linea, ruta_salida, campo_linea=None):
    filas = []
    for feature in features:
        propiedades = feature.get("properties") or {}
        if not _tiene_linea(propiedades, linea, campo_linea):
            continue
        longitud, latitud = feature["geometry"]["coordinates"][:2]  # GeoJSON guarda [lon, lat]
        filas.append({
            "linea": linea,
            "calle": _primer_campo(propiedades, CAMPOS_CALLE),
            "altura": _primer_campo(propiedades, CAMPOS_ALTURA),
            "avenida_cruce": "",  # este dato no viene en el dataset: hay que completarlo a mano
            "latitud": latitud,
            "longitud": longitud,
        })

    if not filas:
        print(f"No encontré paradas de la línea {linea}. Mirá los campos con --campos "
              "y pasá el nombre del campo de la línea con --campo-linea.")
        sys.exit(1)

    with open(ruta_salida, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_CSV)
        escritor.writeheader()
        escritor.writerows(filas)

    print(f"Exporté {len(filas)} paradas de la línea {linea} a {ruta_salida}.")
    print("Completá la columna avenida_cruce (y calle/altura si quedaron vacías) y después cargalo con:")
    print(f"  python cargar_paradas.py {ruta_salida}")


def main():
    parser = argparse.ArgumentParser(description="Carga paradas de colectivo en la base de datos")
    parser.add_argument("archivo", help="CSV para cargar, o GeoJSON para revisar/exportar")
    parser.add_argument("--campos", action="store_true", help="muestra los campos del GeoJSON")
    parser.add_argument("--linea", help="línea a filtrar del GeoJSON, por ejemplo 91")
    parser.add_argument("--exportar", help="CSV de salida para las paradas filtradas")
    parser.add_argument("--campo-linea", help="nombre del campo del GeoJSON que tiene la línea")
    args = parser.parse_args()

    if args.archivo.lower().endswith((".geojson", ".json")):
        features = leer_geojson(args.archivo)
        if args.campos or not args.linea:
            mostrar_campos(features)
        else:
            exportar_linea(features, args.linea, args.exportar or f"paradas_{args.linea}_dataset.csv",
                           args.campo_linea)
    else:
        cargar_csv(args.archivo)


if __name__ == "__main__":
    main()
