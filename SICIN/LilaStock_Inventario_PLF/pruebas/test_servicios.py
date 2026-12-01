import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from inventario.database import InventarioDB
from inventario.servicios import autorizar_y_vender, resumen_para_pantalla


class PruebaServicios(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = InventarioDB(Path(self.tmp.name) / 'inventario.db', cargar_ejemplos=False)
        self.pid = self.db.crear_producto('AB01', 'Marcador', 'Papelería', 1550, 3, 2)

    def tearDown(self):
        self.tmp.cleanup()

    @patch('inventario.servicios.motores.prolog_disponible', return_value=False)
    def test_modo_basico_autoriza_venta_y_deja_constancia(self, _):
        ok, motor, _ = autorizar_y_vender(self.db, self.pid, 2)
        self.assertTrue(ok)
        self.assertIn('Python', motor)
        self.assertEqual(self.db.producto(self.pid)['existencias'], 1)

    @patch('inventario.servicios.motores.prolog_disponible', return_value=False)
    def test_modo_basico_rechaza_venta_insuficiente(self, _):
        ok, motor, _ = autorizar_y_vender(self.db, self.pid, 8)
        self.assertFalse(ok)
        self.assertIn('modo básico', motor)
        self.assertEqual(self.db.producto(self.pid)['existencias'], 3)

    @patch('inventario.servicios.motores.validar_venta_prolog', return_value=True)
    @patch('inventario.servicios.motores.prolog_disponible', return_value=True)
    def test_prolog_real_es_invocado(self, _, validar):
        ok, motor, _ = autorizar_y_vender(self.db, self.pid, 2)
        self.assertTrue(ok)
        validar.assert_called_once_with(3, 2)
        self.assertIn('Prolog', motor)

    @patch('inventario.servicios.motores.haskell_disponible', return_value=False)
    def test_modo_basico_reportes(self, _):
        informe, motor = resumen_para_pantalla(self.db)
        self.assertEqual(informe['valor_centavos'], 3 * 1550)
        self.assertIn('SQLite', motor)

    @patch('inventario.servicios.motores.reporte_haskell', return_value={
        'productos': 1, 'unidades': 3, 'valor_centavos': 4650, 'agotados': 0, 'bajos': 0})
    @patch('inventario.servicios.motores.haskell_disponible', return_value=True)
    def test_haskell_real_es_invocado(self, _, calculo):
        informe, motor = resumen_para_pantalla(self.db)
        self.assertEqual(informe['valor_centavos'], 4650)
        self.assertIn('Haskell', motor)
        calculo.assert_called_once()


if __name__ == '__main__':
    unittest.main()
