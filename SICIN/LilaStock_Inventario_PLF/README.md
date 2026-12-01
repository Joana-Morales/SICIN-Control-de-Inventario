# LilaStock — Inventario inteligente (Windows / Visual Studio Code)

**Aplicación de escritorio, no página web.** Hecha en Python, con interfaz pastel de **Tkinter** y base de datos local **SQLite**. Incluye los programas fuente de **Prolog** (reglas lógicas) y **Haskell** (análisis funcional).

## 1. Abre LilaStock en tu laptop

**Requisitos:** Windows 10/11, Python instalado desde python.org (con Tkinter), Visual Studio Code para editar y ejecutar.

1. Descomprime el archivo ZIP que recibiste.
2. En Visual Studio Code: **Archivo > Abrir carpeta**; selecciona `LilaStock_Inventario_PLF` (la que tiene `main.py`).
3. Abre **Terminal > Nueva terminal**.
4. Ejecuta **exactamente**:

   ```powershell
   py main.py
   ```

   Si Windows no reconoce `py`, intenta `python main.py`.

**Alternativa:** doble clic en `INICIAR_AQUI.bat` desde el Explorador de Windows.

**No uses `pip install`:** la interfaz de Tkinter y SQLite suelen venir incluidas en la instalación oficial de Python para Windows. Tampoco necesitas PySide6.

## 2. Diseño y pantallas

Paleta pastel **lila, rosa, menta, azul y durazno**. Las siete secciones del menú son:

- **Panel principal:** productos, ventas acumuladas, stock bajo, agotados, **más vendidos** y actividad reciente.
- **Productos:** agregar, editar, buscar y dar de baja artículos.
- **Entradas:** registrar la llegada de productos.
- **Ventas:** registrar ventas y descontar stock con validación lógica.
- **Alertas:** identificar agotados y productos debajo de su stock mínimo.
- **Reportes:** valor de inventario, unidades y ranking de ventas.
- **Programación PLF:** ejecutar las pruebas reales de Prolog y Haskell para presentar al profesor.

El primer arranque utiliza una **base nueva con cinco productos y cuatro ventas de DEMOSTRACIÓN**. A partir de ahí se guardan los registros que hagas en la aplicación.

La base está ubicada en:

```text
C:\Users\TU_USUARIO\InventarioInteligentePastel\inventario.db
```

Tus datos no desaparecen al cerrar LilaStock. Esta nueva base es independiente de las versiones anteriores del proyecto.

## 3. Programación Lógica — Prolog

Archivo `logica/reglas.pl`. Comprueba que una venta no supere las existencias y **clasifica productos como `agotado`, `bajo` o `disponible`**. Python ejecuta SWI-Prolog mediante `subprocess` y recoge el resultado.

Para usar Prolog de verdad, instala **SWI-Prolog** desde https://www.swi-prolog.org/Download.html y confirma en una terminal nueva:

```powershell
swipl --version
```

Prueba directa:

```powershell
swipl -q -s logica/reglas.pl -g "validar_venta(3,5)" -t halt
```

Debe escribir `RECHAZADA`. La sección **Alertas** utiliza `consultar_estados` para clasificar todos los productos de forma real.

## 4. Programación Funcional — Haskell

Archivos `funcional/Reportes.hs` y `funcional/MasVendidos.hs`.

- `Reportes.hs`: usa `map`, `filter`, `sum` y `foldl'` para analizar existencias y valor total.
- `MasVendidos.hs`: usa funciones puras, `filter` y `sortBy` para crear el ranking de **productos más vendidos** a partir de ventas de SQLite.

Para usar Haskell de verdad, instala **GHC con GHCup** desde https://www.haskell.org/ghcup/ y confirma:

```powershell
runghc --version
```

Prueba directa del ranking desde PowerShell:

```powershell
"1,4`n2,8`n3,2" | runghc funcional/MasVendidos.hs
```

Debe mostrar los IDs ordenados por ventas: `2,8`, `1,4`, `3,2`.

## 5. ¿Qué pasa si todavía no instalé Prolog o Haskell?

La aplicación abre sin ellos y funciona en **modo básico**:

- Python/SQLite autoriza ventas y presenta alertas.
- SQLite calcula reportes y ranking.
- La interfaz muestra **"Prolog pendiente"** o **"Haskell pendiente"** y **nunca atribuye un cálculo a esos lenguajes** si no se ejecutaron.

Para la exposición donde se evalúa PLF, debes instalar SWI-Prolog y GHC/runghc y comprobar en la sección **Programación PLF** que ambos están `ACTIVO`. Después de instalarlos, cierra y abre de nuevo VS Code para actualizar el PATH.

## 6. Estructura de archivos

```text
LilaStock_Inventario_PLF/
├── main.py                  Inicia la ventana Tkinter
├── INICIAR_AQUI.bat         Inicio rápido para Windows
├── README.md                Esta guía
├── CAPTURA_PANEL.png        Imagen de vista previa
├── inventario/
│   ├── interfaz.py          Colores pastel, pantallas y formularios
│   ├── database.py          Productos, movimientos y SQLite
│   ├── motores.py           Ejecuta Prolog y Haskell
│   └── servicios.py         Coordinación y origen de cada cálculo
├── logica/
│   └── reglas.pl            Reglas de validación y alertas
├── funcional/
│   ├── Reportes.hs          Estadísticas con programación funcional
│   └── MasVendidos.hs       Ranking de ventas con sortBy
└── pruebas/
    └── test_*.py           Pruebas automáticas
```

## 7. Para tu presentación

1. Muestra el panel pastel y la lista **Más vendidos**.
2. Enseña los productos **Agotados** y la clasificación en **Alertas** (Prolog).
3. Intenta vender más unidades de las existentes: Prolog debe rechazar la venta.
4. Haz una venta válida: la existencia y el ranking se actualizan.
5. Abre **Reportes** y muestra el ranking ordenado por Haskell.
6. Ejecuta **Programación PLF** y abre `reglas.pl` y `MasVendidos.hs` en VS Code.

## 8. Pruebas automáticas

Desde la carpeta del proyecto:

```powershell
py -m unittest discover -s pruebas -v
```

## 9. Si aparece un error

- `No module named tkinter`: en el instalador oficial de Python activa **tcl/tk and IDLE**.
- `py no se reconoce`: instala Python desde https://www.python.org/downloads/windows/ o prueba `python main.py`.
- `main.py no se encuentra`: abre en VS Code **la carpeta exacta que contiene `main.py`**.
- `swipl no se reconoce`: instala SWI-Prolog, agrégalo al PATH y reinicia VS Code.
- `runghc no se reconoce`: instala GHC con GHCup, configura PATH y reinicia VS Code.
- El ranking aparece vacío: registra al menos una venta desde el menú **Ventas**.
