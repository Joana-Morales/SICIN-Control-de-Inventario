"""Reglas de aplicación y modo básico cuando faltan los motores de PLF.

La aplicación funciona desde el primer arranque, pero nunca etiqueta una
validación local como ejecución de Prolog o Haskell.
"""
from __future__ import annotations
from inventario import motores
from inventario.database import InventarioDB


def autorizar_y_vender(db: InventarioDB, producto_id: int, cantidad: int):
    """(autorizada, motor, mensaje). Prolog real si está instalado.

    SQLite comprueba otra vez existencias en el UPDATE para evitar sobreventa.
    """
    producto = db.producto(producto_id)
    if producto is None:
        raise ValueError('Selecciona un producto válido.')
    if cantidad <= 0:
        raise ValueError('La cantidad debe ser mayor que cero.')
    if motores.prolog_disponible():
        permitida = motores.validar_venta_prolog(producto['existencias'], cantidad)
        motor = 'Prolog (SWI-Prolog ejecutado)'
    else:
        permitida = producto['existencias'] >= cantidad
        motor = 'Python (modo básico; Prolog no instalado)'
    if not permitida:
        return False, motor, 'Venta rechazada: no hay suficientes existencias.'
    db.venta(producto_id, cantidad)
    return True, motor, 'Venta registrada correctamente.'


def resumen_para_pantalla(db: InventarioDB):
    """(indicadores, motor). Haskell real si está instalado, SQL si no."""
    if motores.haskell_disponible():
        r = motores.reporte_haskell(db.productos())
        r['ventas_centavos'] = db.resumen()['ventas_centavos']
        return r, 'Haskell (runghc ejecutado)'
    return db.resumen(), 'SQLite (modo básico; Haskell no instalado)'


def ranking_para_pantalla(db: InventarioDB):
    """(productos ordenados por Haskell o SQL, origen de la clasificacion)."""
    lista = db.mas_vendidos(1000)
    if motores.haskell_disponible():
        ids = motores.ranking_haskell(lista)
        por_id = {int(p['id']): p for p in lista}
        return [por_id[ident] for ident, _ in ids if ident in por_id], 'Haskell (runghc ejecutado)'
    return lista, 'SQLite (modo basico; instala Haskell para ordenar)'


def estados_para_pantalla(db: InventarioDB):
    """(lista con estado, fuente). Prolog clasifica cuando esta disponible."""
    productos = db.productos()
    if motores.prolog_disponible():
        estados = motores.estados_prolog(productos)
        motor = 'Prolog (SWI-Prolog ejecutado)'
    else:
        estados = {p['id']: ('agotado' if p['existencias'] == 0
                             else 'bajo' if p['existencias'] <= p['minimo']
                             else 'disponible') for p in productos}
        motor = 'Python (modo basico; instala Prolog para clasificar)'
    return [{**p, 'estado': estados[p['id']]} for p in productos], motor
