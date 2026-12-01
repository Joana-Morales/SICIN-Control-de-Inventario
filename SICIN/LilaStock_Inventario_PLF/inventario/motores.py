"""Integración real con SWI-Prolog y Haskell mediante procesos externos."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys


def carpeta_recursos():
    # Compatible con ejecución en Python y empaquetado con PyInstaller.
    return Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))


def prolog_disponible():
    return bool(shutil.which('swipl'))


def haskell_disponible():
    return bool(shutil.which('runghc') or shutil.which('runhaskell'))


def validar_venta_prolog(existencias: int, cantidad: int) -> bool:
    """La autorización se toma de Prolog; no se simula mediante Python."""
    ejecutable = shutil.which('swipl')
    if not ejecutable:
        raise RuntimeError('No se encontró SWI-Prolog (swipl). Instálalo y reinicia la aplicación.')
    if existencias < 0 or cantidad <= 0:
        raise ValueError('Las cantidades no son válidas.')
    archivo = carpeta_recursos() / 'logica' / 'reglas.pl'
    if not archivo.is_file():
        raise RuntimeError(f'Falta el archivo de reglas: {archivo}')
    consulta = f'validar_venta({int(existencias)},{int(cantidad)})'
    try:
        p = subprocess.run([ejecutable, '-q', '-s', str(archivo), '-g', consulta, '-t', 'halt'],
                           capture_output=True, text=True, timeout=8, check=True)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        raise RuntimeError(f'Error al consultar Prolog: {e}') from e
    respuesta = p.stdout.strip()
    if respuesta not in ('AUTORIZADA', 'RECHAZADA'):
        raise RuntimeError(f'Respuesta inesperada de Prolog: {respuesta or p.stderr.strip()}')
    return respuesta == 'AUTORIZADA'


def reporte_haskell(productos: list[dict]) -> dict[str, int]:
    """Envía datos por stdin; Haskell calcula el informe y responde por stdout."""
    ejecutable = shutil.which('runghc') or shutil.which('runhaskell')
    if not ejecutable:
        raise RuntimeError('No se encontró GHC/runghc. Instala GHCup y Haskell, y reinicia la aplicación.')
    archivo = carpeta_recursos() / 'funcional' / 'Reportes.hs'
    if not archivo.is_file():
        raise RuntimeError(f'Falta el archivo Haskell: {archivo}')
    # El formato está estrictamente controlado por el programa: enteros sin texto libre.
    entrada = ''.join(f"{p['precio_centavos']},{p['existencias']},{p['minimo']}\n" for p in productos)
    try:
        p = subprocess.run([ejecutable, str(archivo)], input=entrada,
                           capture_output=True, text=True, timeout=20, check=True)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        detalle = e.stderr if isinstance(e, subprocess.CalledProcessError) else str(e)
        raise RuntimeError(f'Error al ejecutar Haskell: {detalle}') from e
    try:
        resultado = dict(linea.strip().split('=', 1) for linea in p.stdout.splitlines() if '=' in linea)
        claves = ('productos', 'unidades', 'valor_centavos', 'agotados', 'bajos')
        return {k: int(resultado[k]) for k in claves}
    except (KeyError, ValueError) as e:
        raise RuntimeError(f'Haskell devolvió un resultado inesperado: {p.stdout!r} {p.stderr!r}') from e


def estados_prolog(productos: list[dict]) -> dict[int, str]:
    """Clasifica todos los productos con reglas de Prolog en una ejecucion.

    Transfiere solamente enteros por stdin, sin interpolar texto de usuarios.
    """
    ejecutable = shutil.which('swipl')
    if not ejecutable:
        raise RuntimeError('SWI-Prolog no esta instalado o no esta en PATH.')
    archivo = carpeta_recursos() / 'logica' / 'reglas.pl'
    entrada = ''.join(f"{int(p['id'])},{int(p['existencias'])},{int(p['minimo'])}\n" for p in productos)
    try:
        salida = subprocess.run([ejecutable, '-q', '-s', str(archivo),
                                 '-g', 'consultar_estados', '-t', 'halt'],
                                input=entrada, capture_output=True, text=True,
                                timeout=12, check=True)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        raise RuntimeError(f'Error al clasificar existencias con Prolog: {e}') from e
    try:
        estados = {}
        for linea in salida.stdout.splitlines():
            identificador, estado = linea.split(',', 1)
            estado = estado.strip()
            if estado not in ('agotado', 'bajo', 'disponible'):
                raise ValueError('estado no valido')
            estados[int(identificador)] = estado
        if set(estados) != {int(p['id']) for p in productos}:
            raise ValueError('la respuesta de Prolog esta incompleta')
        return estados
    except (ValueError, KeyError) as e:
        raise RuntimeError(f'Respuesta inesperada de Prolog: {salida.stdout!r}') from e


def ranking_haskell(ventas: list[dict]) -> list[tuple[int, int]]:
    """Ordena por unidades vendidas en Haskell (funcional/MasVendidos.hs)."""
    ejecutable = shutil.which('runghc') or shutil.which('runhaskell')
    if not ejecutable:
        raise RuntimeError('runghc (GHC/Haskell) no esta instalado o no esta en PATH.')
    archivo = carpeta_recursos() / 'funcional' / 'MasVendidos.hs'
    entrada = ''.join(f"{int(p['id'])},{int(p['unidades_vendidas'])}\n" for p in ventas)
    try:
        salida = subprocess.run([ejecutable, str(archivo)], input=entrada,
                                capture_output=True, text=True, timeout=25, check=True)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        raise RuntimeError(f'Error al ejecutar ranking Haskell: {e}') from e
    try:
        ranking = []
        for linea in salida.stdout.splitlines():
            ident, uds = linea.strip().split(',', 1)
            ranking.append((int(ident), int(uds)))
        if {ident for ident, _ in ranking} != {int(p['id']) for p in ventas}:
            raise ValueError('ranking incompleto')
        return ranking
    except ValueError as e:
        raise RuntimeError(f'Respuesta inesperada de Haskell: {salida.stdout!r}') from e
