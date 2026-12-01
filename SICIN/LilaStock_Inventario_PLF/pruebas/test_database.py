import sqlite3
import tempfile
import unittest
from pathlib import Path

from inventario.database import InventarioDB


class PruebasInventario(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory()
        self.db = InventarioDB(Path(self.temporal.name) / 'pruebas.db', cargar_ejemplos=False)

    def tearDown(self):
        self.temporal.cleanup()

    def test_registro_entrada_y_venta(self):
        item = self.db.crear_producto('a100', 'Papel', 'Papelería', 2550, 5, 3)
        self.assertEqual(self.db.producto(item)['codigo'], 'A100')
        self.db.entrada(item, 10)
        self.assertEqual(self.db.producto(item)['existencias'], 15)
        self.db.venta(item, 7)
        self.assertEqual(self.db.producto(item)['existencias'], 8)
        self.assertEqual(self.db.resumen()['ventas_centavos'], 7 * 2550)
        self.assertEqual(len(self.db.movimientos()), 3)

    def test_no_permite_stock_negativo(self):
        item = self.db.crear_producto('A200', 'Goma', 'Papelería', 1000, 2, 4)
        with self.assertRaises(ValueError):
            self.db.venta(item, 3)
        self.assertEqual(self.db.producto(item)['existencias'], 2)
        self.assertEqual(len(self.db.movimientos()), 1)

    def test_alertas_y_baja_logica(self):
        agotado = self.db.crear_producto('A300', 'Regla', 'Escuela', 100, 0, 3)
        bajo = self.db.crear_producto('A301', 'Lápiz', 'Escuela', 100, 2, 3)
        r = self.db.resumen()
        self.assertEqual((r['agotados'], r['bajos']), (1, 1))
        self.db.eliminar_producto(bajo)
        self.assertIsNone(self.db.producto(bajo))
        self.assertEqual(self.db.resumen()['bajos'], 0)
        self.assertEqual(len(self.db.movimientos()), 1)

    def test_sku_unico(self):
        self.db.crear_producto('A400', 'Cuaderno', 'Escuela', 100, 1, 1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.crear_producto('a400', 'Otro', 'Escuela', 100, 1, 1)

    def test_ejemplos_solo_una_vez(self):
        ruta = Path(self.temporal.name) / 'ejemplos.db'
        a = InventarioDB(ruta)
        cantidad = len(a.productos())
        b = InventarioDB(ruta)
        self.assertEqual(cantidad, len(b.productos()))
        self.assertGreater(cantidad, 0)


if __name__ == '__main__':
    unittest.main()
