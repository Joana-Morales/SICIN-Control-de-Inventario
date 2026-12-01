import subprocess
import unittest
from unittest.mock import patch
from inventario import motores


class PruebasIntegracion(unittest.TestCase):
    @patch('inventario.motores.shutil.which', return_value=None)
    def test_sin_prolog_bloquea_venta(self, _):
        with self.assertRaises(RuntimeError):
            motores.validar_venta_prolog(10, 2)

    @patch('inventario.motores.shutil.which', return_value='/usr/bin/swipl')
    @patch('inventario.motores.subprocess.run')
    def test_respuesta_prolog(self, ejecutar, _):
        ejecutar.return_value = subprocess.CompletedProcess([], 0, stdout='RECHAZADA', stderr='')
        self.assertFalse(motores.validar_venta_prolog(1, 2))
        args = ejecutar.call_args.args[0]
        self.assertIn('validar_venta(1,2)', args)
        ejecutar.return_value = subprocess.CompletedProcess([], 0, stdout='AUTORIZADA', stderr='')
        self.assertTrue(motores.validar_venta_prolog(3, 2))

    @patch('inventario.motores.shutil.which', return_value='/usr/bin/runghc')
    @patch('inventario.motores.subprocess.run')
    def test_lectura_de_reporte_haskell(self, ejecutar, _):
        ejecutar.return_value = subprocess.CompletedProcess([], 0,
            stdout='productos=1\nunidades=3\nvalor_centavos=6000\nagotados=0\nbajos=1\n', stderr='')
        r = motores.reporte_haskell([{'precio_centavos': 2000, 'existencias': 3, 'minimo': 5}])
        self.assertEqual(r['valor_centavos'], 6000)
        self.assertIn('2000,3,5', ejecutar.call_args.kwargs['input'])


if __name__ == '__main__':
    unittest.main()
