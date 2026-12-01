"""Persistencia SQLite del inventario. Todos los movimientos son transaccionales."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import sqlite3

DEFAULT_DB = Path.home() / "InventarioInteligentePastel" / "inventario.db"


class InventarioDB:
    def __init__(self, ruta: Path | str = DEFAULT_DB, *, cargar_ejemplos: bool = True):
        self.ruta = Path(ruta)
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self._crear_tablas()
        if cargar_ejemplos:
            self._ejemplos_primera_vez()

    @contextmanager
    def conexion(self):
        con = sqlite3.connect(str(self.ruta), timeout=15)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys=ON")
        try:
            with con:
                yield con
        finally:
            con.close()

    @staticmethod
    def ahora():
        return datetime.now().astimezone().isoformat(timespec="seconds")

    def _crear_tablas(self):
        with self.conexion() as con:
            con.executescript("""
                CREATE TABLE IF NOT EXISTS configuracion (
                    clave TEXT PRIMARY KEY,
                    valor TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS productos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    codigo TEXT NOT NULL UNIQUE,
                    nombre TEXT NOT NULL,
                    categoria TEXT NOT NULL DEFAULT 'General',
                    precio_centavos INTEGER NOT NULL CHECK(precio_centavos >= 0),
                    existencias INTEGER NOT NULL CHECK(existencias >= 0),
                    minimo INTEGER NOT NULL DEFAULT 5 CHECK(minimo >= 0),
                    activo INTEGER NOT NULL DEFAULT 1 CHECK(activo IN (0,1))
                );
                CREATE TABLE IF NOT EXISTS movimientos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    producto_id INTEGER NOT NULL REFERENCES productos(id),
                    tipo TEXT NOT NULL CHECK(tipo IN ('INICIAL','ENTRADA','VENTA')),
                    cantidad INTEGER NOT NULL CHECK(cantidad > 0),
                    precio_centavos INTEGER NOT NULL CHECK(precio_centavos >= 0),
                    fecha TEXT NOT NULL,
                    nota TEXT NOT NULL DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS idx_movimientos_fecha ON movimientos(fecha);
            """)

    def _ejemplos_primera_vez(self):
        with self.conexion() as con:
            ya = con.execute("SELECT valor FROM configuracion WHERE clave='ejemplos_cargados'").fetchone()
            if ya:
                return
            muestra = [
                ("A001", "Arroz 1 kg", "Abarrotes", 2800, 14, 5),
                ("A002", "Aceite 1 L", "Abarrotes", 4200, 3, 5),
                ("A003", "Leche 1 L", "Lácteos", 2600, 0, 4),
                ("A004", "Azúcar 1 kg", "Abarrotes", 3000, 9, 4),
                ("A005", "Café 200 g", "Bebidas", 6500, 2, 3),
            ]
            if con.execute("SELECT COUNT(*) FROM productos").fetchone()[0] == 0:
                # Ventas ficticias SOLO en la base nueva, para que el panel
                # muestre los mas vendidos desde la primera ejecucion.
                ventas_demo = {"A001": 8, "A002": 2, "A004": 5, "A005": 3}
                for codigo, nombre, cat, precio, stock, minimo in muestra:
                    inicial = stock + ventas_demo.get(codigo, 0)
                    cur = con.execute("""INSERT INTO productos
                        (codigo,nombre,categoria,precio_centavos,existencias,minimo)
                        VALUES (?,?,?,?,?,?)""", (codigo, nombre, cat, precio, inicial, minimo))
                    pid = cur.lastrowid
                    if inicial:
                        con.execute("""INSERT INTO movimientos
                            (producto_id,tipo,cantidad,precio_centavos,fecha,nota)
                            VALUES (?,'INICIAL',?,?,?,?)""",
                            (pid, inicial, precio, self.ahora(), 'Datos de demostración'))
                    vendido = ventas_demo.get(codigo, 0)
                    if vendido:
                        con.execute("UPDATE productos SET existencias=existencias-? WHERE id=?",
                                    (vendido, pid))
                        con.execute("""INSERT INTO movimientos
                            (producto_id,tipo,cantidad,precio_centavos,fecha,nota)
                            VALUES (?,'VENTA',?,?,?,?)""",
                            (pid, vendido, precio, self.ahora(), 'Venta de ejemplo'))
            con.execute("INSERT INTO configuracion (clave,valor) VALUES ('ejemplos_cargados','si')")

    def productos(self):
        with self.conexion() as con:
            return [dict(x) for x in con.execute("""
                SELECT * FROM productos WHERE activo=1 ORDER BY nombre COLLATE NOCASE
            """)]

    def producto(self, producto_id: int):
        with self.conexion() as con:
            fila = con.execute("SELECT * FROM productos WHERE id=? AND activo=1", (producto_id,)).fetchone()
            return dict(fila) if fila else None

    def crear_producto(self, codigo: str, nombre: str, categoria: str,
                       precio_centavos: int, existencias: int, minimo: int):
        codigo = codigo.strip().upper()
        nombre = nombre.strip()
        categoria = categoria.strip() or "General"
        if not codigo or not nombre:
            raise ValueError("El código y el nombre son obligatorios.")
        if min(precio_centavos, existencias, minimo) < 0:
            raise ValueError("No se permiten valores negativos.")
        with self.conexion() as con:
            cur = con.execute("""INSERT INTO productos
                (codigo,nombre,categoria,precio_centavos,existencias,minimo)
                VALUES (?,?,?,?,?,?)""",
                (codigo, nombre, categoria, precio_centavos, existencias, minimo))
            if existencias > 0:
                con.execute("""INSERT INTO movimientos
                    (producto_id,tipo,cantidad,precio_centavos,fecha,nota)
                    VALUES (?,'INICIAL',?,?,?,?)""",
                    (cur.lastrowid, existencias, precio_centavos, self.ahora(), 'Existencias iniciales'))
        return cur.lastrowid

    def editar_producto(self, producto_id: int, codigo: str, nombre: str,
                        categoria: str, precio_centavos: int, minimo: int):
        codigo, nombre = codigo.strip().upper(), nombre.strip()
        if not codigo or not nombre:
            raise ValueError("El código y el nombre son obligatorios.")
        if min(precio_centavos, minimo) < 0:
            raise ValueError("No se permiten valores negativos.")
        with self.conexion() as con:
            cur = con.execute("""UPDATE productos SET codigo=?,nombre=?,categoria=?,
                precio_centavos=?,minimo=? WHERE id=? AND activo=1""",
                (codigo, nombre, categoria.strip() or 'General', precio_centavos, minimo, producto_id))
            if cur.rowcount != 1:
                raise ValueError("El producto no existe o fue eliminado.")

    def eliminar_producto(self, producto_id: int):
        # Baja lógica: conserva el historial de movimientos.
        with self.conexion() as con:
            cur = con.execute("UPDATE productos SET activo=0 WHERE id=? AND activo=1", (producto_id,))
            if cur.rowcount != 1:
                raise ValueError("El producto no existe o ya fue eliminado.")

    def entrada(self, producto_id: int, cantidad: int):
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")
        with self.conexion() as con:
            cur = con.execute("""UPDATE productos SET existencias=existencias+?
                WHERE id=? AND activo=1""", (cantidad, producto_id))
            if cur.rowcount != 1:
                raise ValueError("Producto no encontrado.")
            precio = con.execute("SELECT precio_centavos FROM productos WHERE id=?", (producto_id,)).fetchone()[0]
            con.execute("""INSERT INTO movimientos (producto_id,tipo,cantidad,precio_centavos,fecha,nota)
                VALUES (?,'ENTRADA',?,?,?,?)""",
                (producto_id, cantidad, precio, self.ahora(), 'Entrada de mercancía'))

    def venta(self, producto_id: int, cantidad: int):
        """Se invoca únicamente después de la autorización de Prolog.

        La condición del UPDATE protege ante descuentos simultáneos.
        """
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")
        with self.conexion() as con:
            cur = con.execute("""UPDATE productos SET existencias=existencias-?
                WHERE id=? AND activo=1 AND existencias>=?""",
                (cantidad, producto_id, cantidad))
            if cur.rowcount != 1:
                raise ValueError("Venta rechazada: existencias insuficientes o producto inexistente.")
            precio = con.execute("SELECT precio_centavos FROM productos WHERE id=?", (producto_id,)).fetchone()[0]
            con.execute("""INSERT INTO movimientos (producto_id,tipo,cantidad,precio_centavos,fecha,nota)
                VALUES (?,'VENTA',?,?,?,?)""",
                (producto_id, cantidad, precio, self.ahora(), 'Venta de mostrador'))

    def resumen(self):
        with self.conexion() as con:
            fila = con.execute("""SELECT
                COUNT(*) AS productos,
                COALESCE(SUM(existencias),0) AS unidades,
                COALESCE(SUM(existencias*precio_centavos),0) AS valor_centavos,
                COALESCE(SUM(CASE WHEN existencias=0 THEN 1 ELSE 0 END),0) AS agotados,
                COALESCE(SUM(CASE WHEN existencias>0 AND existencias<=minimo THEN 1 ELSE 0 END),0) AS bajos
                FROM productos WHERE activo=1""").fetchone()
            ventas = con.execute("SELECT COALESCE(SUM(cantidad*precio_centavos),0) FROM movimientos WHERE tipo='VENTA'").fetchone()[0]
            return dict(fila) | {"ventas_centavos": ventas}

    def movimientos(self, limite: int = 100):
        with self.conexion() as con:
            return [dict(x) for x in con.execute("""SELECT m.id, m.fecha, m.tipo,
                p.nombre AS producto, m.cantidad, m.precio_centavos, m.nota
                FROM movimientos m JOIN productos p ON p.id=m.producto_id
                ORDER BY m.id DESC LIMIT ?""", (limite,))]

    def mas_vendidos(self, limite: int = 8):
        """Ranking real a partir de movimientos de VENTA, sin datos inventados."""
        with self.conexion() as con:
            return [dict(fila) for fila in con.execute("""
                SELECT p.id, p.codigo, p.nombre, p.categoria,
                    SUM(m.cantidad) AS unidades_vendidas,
                    SUM(m.cantidad * m.precio_centavos) AS ingresos_centavos
                FROM movimientos m
                JOIN productos p ON p.id=m.producto_id
                WHERE m.tipo='VENTA' AND p.activo=1
                GROUP BY p.id
                ORDER BY unidades_vendidas DESC, p.nombre COLLATE NOCASE ASC
                LIMIT ?
            """, (limite,))]

    def ventas_recientes(self, limite: int = 30):
        """Solo movimientos de venta para la vista de ventas."""
        return [m for m in self.movimientos(max(100, limite * 2))
                if m['tipo'] == 'VENTA'][:limite]
