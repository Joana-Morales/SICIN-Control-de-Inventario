"""Pruebas de ranking de ventas, alertas y motores de PLF."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from inventario.database import InventarioDB
from inventario import motores, servicios


class PanelNuevo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = InventarioDB(Path(self.tmp.name) / 'demo.db', cargar_ejemplos=False)
        self.a = self.db.crear_producto('A1', 'Arroz', 'Comida', 2100, 20, 3)
        self.b = self.db.crear_producto('B1', 'Aceite', 'Comida', 4000, 10, 2)
        self.c = self.db.crear_producto('C1', 'Leche', 'Lacteos', 2000, 0, 5)

    def tearDown(self):
        self.tmp.cleanup()

    def test_ranking_movimientos_reales(self):
        self.db.venta(self.a, 4)
        self.db.venta(self.b, 6)
        self.db.venta(self.a, 4)
        r = self.db.mas_vendidos()
        self.assertEqual([p['id'] for p in r], [self.a, self.b])
        self.assertEqual(r[0]['unidades_vendidas'], 8)
        self.assertEqual(r[0]['ingresos_centavos'], 8 * 2100)
        self.assertEqual(self.db.producto(self.c)['existencias'], 0)

    @patch('inventario.servicios.motores.haskell_disponible', return_value=False)
    def test_ranking_sin_haskell_indica_fuente(self, _):
        self.db.venta(self.a, 2)
        ranking, origen = servicios.ranking_para_pantalla(self.db)
        self.assertEqual(ranking[0]['nombre'], 'Arroz')
        self.assertIn('SQLite', origen)

    @patch('inventario.servicios.motores.ranking_haskell', return_value=[(2, 4), (1, 3)])
    @patch('inventario.servicios.motores.haskell_disponible', return_value=True)
    def test_ranking_llama_haskell(self, _, ejecutar):
        self.db.venta(self.a, 3)
        self.db.venta(self.b, 4)
        ranking, fuente = servicios.ranking_para_pantalla(self.db)
        self.assertEqual([p['id'] for p in ranking], [self.b, self.a])
        self.assertIn('Haskell', fuente)
        ejecutar.assert_called_once()

    @patch('inventario.servicios.motores.prolog_disponible', return_value=False)
    def test_alertas_python_explicito(self, _):
        productos, motor = servicios.estados_para_pantalla(self.db)
        estados = {p['codigo']: p['estado'] for p in productos}
        self.assertEqual(estados['C1'], 'agotado')
        self.assertIn('Python', motor)

    @patch('inventario.servicios.motores.estados_prolog', return_value={1:'disponible', 2:'disponible', 3:'agotado'})
    @patch('inventario.servicios.motores.prolog_disponible', return_value=True)
    def test_alertas_prolog_ejecutado(self, _, ejecutar):
        productos, motor = servicios.estados_para_pantalla(self.db)
        self.assertEqual([p['estado'] for p in productos if p['codigo']=='C1'], ['agotado'])
        self.assertIn('Prolog', motor)
        ejecutar.assert_called_once()

    def test_datos_ejemplo_incluyen_ventas_y_no_se_duplican(self):
        ruta = Path(self.tmp.name) / 'ejemplo.db'
        db = InventarioDB(ruta)
        ranking = db.mas_vendidos()
        self.assertGreater(len(ranking), 0)
        antes = len(db.movimientos())
        InventarioDB(ruta)
        self.assertEqual(antes, len(db.movimientos()))
        self.assertEqual(db.resumen()['agotados'], 1)


if __name__ == '__main__':
    unittest.main()
