"""Base de datos SQLite con las paradas de colectivo."""

import sqlite3
from contextlib import closing
from pathlib import Path

RUTA_DB = Path(__file__).parent / "paradas.db"


def conectar(ruta=RUTA_DB):
    conexion = sqlite3.connect(ruta)
    conexion.row_factory = sqlite3.Row  # permite leer las columnas por nombre
    return conexion


def crear_tablas(ruta=RUTA_DB):
    with closing(conectar(ruta)) as conexion, conexion:
        conexion.execute(
            """
            CREATE TABLE IF NOT EXISTS paradas (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                linea         TEXT    NOT NULL,
                calle         TEXT    NOT NULL,
                altura        INTEGER,
                avenida_cruce TEXT,
                latitud       REAL    NOT NULL,
                longitud      REAL    NOT NULL,
                UNIQUE (linea, latitud, longitud)
            )
            """
        )


def insertar_parada(linea, calle, altura, avenida_cruce, latitud, longitud, ruta=RUTA_DB):
    """Guarda una parada. Si ya existe (misma línea y coordenadas) no la duplica.
    Devuelve True si la insertó."""
    with closing(conectar(ruta)) as conexion, conexion:
        cursor = conexion.execute(
            """
            INSERT OR IGNORE INTO paradas (linea, calle, altura, avenida_cruce, latitud, longitud)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (linea, calle, altura, avenida_cruce, latitud, longitud),
        )
        return cursor.rowcount == 1


def paradas_en_zona(latitud, longitud, margen_grados, ruta=RUTA_DB):
    """Trae solo las paradas dentro de un cuadrado alrededor del punto, para no
    calcular la distancia contra toda la tabla."""
    with closing(conectar(ruta)) as conexion:
        filas = conexion.execute(
            """
            SELECT * FROM paradas
            WHERE latitud  BETWEEN ? AND ?
              AND longitud BETWEEN ? AND ?
            """,
            (
                latitud - margen_grados, latitud + margen_grados,
                longitud - margen_grados, longitud + margen_grados,
            ),
        ).fetchall()
    return [dict(fila) for fila in filas]


def contar_paradas(ruta=RUTA_DB):
    with closing(conectar(ruta)) as conexion:
        return conexion.execute("SELECT COUNT(*) FROM paradas").fetchone()[0]
