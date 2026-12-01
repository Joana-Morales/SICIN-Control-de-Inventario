"""Interfaz pastel para Windows construida solo con Tkinter (biblioteca estándar).

Incluye un dashboard con más vendidos y agotados; registra productos, entradas
 y ventas; identifica qué cálculos provienen realmente de Prolog y Haskell.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from inventario import motores, servicios
from inventario.database import InventarioDB, DEFAULT_DB

# Paleta lila y colores pastel
BG = '#F8F6FC'
SIDEBAR = '#EDE7F9'
WHITE = '#FFFFFF'
LILAC = '#E8DEFB'
LILAC_LIGHT = '#F3EEFC'
VIOLET = '#8067BC'
VIOLET_DARK = '#624C91'
MINT = '#DFF5EC'
PINK = '#FFE8EF'
BLUE = '#E2F0FC'
PEACH = '#FFF0DF'
TEXT = '#403852'
MUTED = '#8B819E'
BORDER = '#EBE6F3'
DANGER = '#C76F84'
TEAL = '#398979'
FONT = 'Segoe UI'


def dinero(centavos: int) -> str:
    return f'${centavos / 100:,.2f}'


def centavos_desde_texto(texto: str) -> int:
    try:
        n = Decimal(texto.strip().replace(',', '.'))
        if not n.is_finite() or n < 0 or n.as_tuple().exponent < -2:
            raise ValueError()
        return int(n * 100)
    except (InvalidOperation, ValueError) as ex:
        raise ValueError('Escribe un precio válido, por ejemplo: 25.50') from ex


def entero(texto: str, titulo: str, *, minimo=0) -> int:
    try:
        n = int(texto.strip())
    except ValueError as ex:
        raise ValueError(f'{titulo}: escribe un número entero.') from ex
    if n < minimo:
        raise ValueError(f'{titulo}: debe ser mayor o igual que {minimo}.')
    return n


def etiqueta(parent, texto, tam=10, color=TEXT, negrita=False, **kw):
    fondo = parent.cget('bg')
    return tk.Label(parent, text=texto, font=(FONT, tam, 'bold' if negrita else 'normal'),
                    bg=fondo, fg=color, **kw)


def boton(parent, texto, comando, fondo=VIOLET, color=WHITE, *, pequeno=False):
    return tk.Button(parent, text=texto, command=comando, cursor='hand2',
                     font=(FONT, 9 if pequeno else 10, 'bold'),
                     bg=fondo, fg=color, activebackground=VIOLET_DARK if fondo == VIOLET else fondo,
                     activeforeground=color, bd=0, relief='flat', highlightthickness=0,
                     padx=13 if pequeno else 17, pady=7 if pequeno else 10)


def superficie(parent, fondo=WHITE):
    return tk.Frame(parent, bg=fondo, highlightbackground=BORDER, highlightthickness=1)


class InventarioApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title('SICIN | Sistema de Control de Inventario')
        self.root.geometry('1280x820')
        self.root.minsize(980, 650)
        self.root.configure(bg=BG)
        self.db = InventarioDB()
        self.seccion = 'inicio'
        self.estado = tk.StringVar(value='Listo · Datos almacenados en SQLite')
        self._estilos()
        self._estructura()
        self.ver_inicio()

    def _estilos(self):
        st = ttk.Style(self.root)
        st.theme_use('clam')
        st.configure('Pastel.Treeview', background=WHITE, fieldbackground=WHITE,
                     foreground=TEXT, borderwidth=0, relief='flat', rowheight=37,
                     font=(FONT, 10))
        st.configure('Pastel.Treeview.Heading', background=LILAC_LIGHT, foreground=VIOLET_DARK,
                     padding=(12, 10), font=(FONT, 10, 'bold'), borderwidth=0, relief='flat')
        st.map('Pastel.Treeview', background=[('selected', LILAC)],
               foreground=[('selected', VIOLET_DARK)])
        st.map('Pastel.Treeview.Heading', background=[('active', LILAC)])
        st.configure('Pastel.TCombobox', padding=8, font=(FONT, 10),
                     fieldbackground=WHITE, background=WHITE, foreground=TEXT,
                     bordercolor=BORDER, arrowcolor=VIOLET_DARK)
        st.map('Pastel.TCombobox', fieldbackground=[('readonly', WHITE)],
               selectbackground=[('readonly', WHITE)], selectforeground=[('readonly', TEXT)])
        st.configure('Pastel.Vertical.TScrollbar', background=LILAC,
                     troughcolor=BG, arrowcolor=VIOLET_DARK, bordercolor=BG)

    def _estructura(self):
        self.left = tk.Frame(self.root, bg=SIDEBAR, width=218)
        self.left.pack(side='left', fill='y')
        self.left.pack_propagate(False)
        logo = tk.Frame(self.left, bg=SIDEBAR)
        logo.pack(fill='x', padx=19, pady=(25, 5))
        tk.Label(logo, text='◈', bg=VIOLET, fg=WHITE, width=2, height=1,
                 font=(FONT, 22, 'bold')).pack(side='left', padx=(0, 10))
        group = tk.Frame(logo, bg=SIDEBAR)
        group.pack(side='left')
        etiqueta(group, 'SICIN', 17, VIOLET_DARK, True, anchor='w').pack(anchor='w')
        etiqueta(group, 'Control de inventario', 9, MUTED).pack(anchor='w')
        etiqueta(self.left, 'MENÚ PRINCIPAL', 9, MUTED, True).pack(anchor='w', padx=22, pady=(35, 14))
        self.nav_buttons = {}
        enlaces = [
            ('inicio', '⌂   Panel principal', self.ver_inicio),
            ('productos', '▦   Productos', self.ver_productos),
            ('entradas', '＋   Entradas', self.ver_entradas),
            ('ventas', '◈   Ventas', self.ver_ventas),
            ('alertas', '⚠   Alertas', self.ver_alertas),
            ('reportes', '▤   Reportes', self.ver_reportes),
            ('plf', '◇   Programación PLF', self.ver_plf),
        ]
        for key, text, command in enlaces:
            b = tk.Button(self.left, text=text, command=command,
                          font=(FONT, 10, 'bold'), bg=SIDEBAR, fg=TEXT,
                          activebackground=LILAC, activeforeground=VIOLET_DARK,
                          bd=0, relief='flat', padx=18, pady=13, anchor='w', cursor='hand2')
            b.pack(fill='x', padx=11, pady=2)
            self.nav_buttons[key] = b
        tk.Frame(self.left, bg=SIDEBAR).pack(fill='both', expand=True)
        promo = tk.Frame(self.left, bg=LILAC)
        promo.pack(fill='x', padx=15, pady=(0, 17))
        etiqueta(promo, '✦  Proyecto PLF', 11, VIOLET_DARK, True).pack(anchor='w', padx=12, pady=(12, 3))
        etiqueta(promo, 'Prolog · Haskell · Python', 9, VIOLET_DARK).pack(anchor='w', padx=12, pady=(0, 12))
        etiqueta(self.left, 'Aplicación local · SQLite', 9, MUTED).pack(padx=17, pady=(0, 17))

        self.main = tk.Frame(self.root, bg=BG)
        self.main.pack(side='left', fill='both', expand=True)
        self.top = tk.Frame(self.main, bg=BG)
        self.top.pack(fill='x', padx=28, pady=(20, 4))
        etiqueta(self.top, 'Tu negocio, en orden ✦', 10, VIOLET_DARK, True).pack(side='left')
        self.origen = tk.Label(self.top, text='PLF  ·  Python / SQLite', bg=LILAC_LIGHT,
                               fg=VIOLET_DARK, padx=12, pady=5, font=(FONT, 9, 'bold'))
        self.origen.pack(side='right')

        marco = tk.Frame(self.main, bg=BG)
        marco.pack(fill='both', expand=True, padx=(25, 13), pady=(7, 0))
        self.scroll_y = ttk.Scrollbar(marco, orient='vertical', style='Pastel.Vertical.TScrollbar')
        self.scroll_y.pack(side='right', fill='y')
        self.canvas = tk.Canvas(marco, bg=BG, bd=0, highlightthickness=0,
                                yscrollcommand=self.scroll_y.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        self.scroll_y.configure(command=self.canvas.yview)
        self.body = tk.Frame(self.canvas, bg=BG)
        self.body_id = self.canvas.create_window((0, 0), window=self.body, anchor='nw')
        self.body.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfigure(self.body_id, width=e.width))
        self.root.bind_all('<MouseWheel>', self._scroll, add='+')
        self.root.bind_all('<Button-4>', lambda e: self.canvas.yview_scroll(-2, 'units'), add='+')
        self.root.bind_all('<Button-5>', lambda e: self.canvas.yview_scroll(2, 'units'), add='+')
        tk.Label(self.main, textvariable=self.estado, bg=WHITE, fg=MUTED, anchor='w',
                 padx=26, pady=9, font=(FONT, 9)).pack(fill='x', side='bottom')

    def _scroll(self, event):
        if event.delta:
            self.canvas.yview_scroll(-int(event.delta / 120), 'units')

    def _pagina(self, clave, titulo, subtitulo):
        self.seccion = clave
        for c, b in self.nav_buttons.items():
            b.configure(bg=LILAC if c == clave else SIDEBAR,
                        fg=VIOLET_DARK if c == clave else TEXT)
        for child in self.body.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)
        cab = tk.Frame(self.body, bg=BG)
        cab.pack(fill='x', pady=(5, 19), padx=(2, 12))
        etiqueta(cab, titulo, 24, TEXT, True).pack(anchor='w')
        etiqueta(cab, subtitulo, 10, MUTED).pack(anchor='w', pady=(3, 0))
        return cab

    def _tarjetas(self, datos):
        fila = tk.Frame(self.body, bg=BG)
        fila.pack(fill='x', padx=(0, 12), pady=(0, 19))
        for i in range(len(datos)):
            fila.grid_columnconfigure(i, weight=1, uniform='kpi')
        for i, (tit, val, fondo, signo, pie) in enumerate(datos):
            card = tk.Frame(fila, bg=fondo, padx=15, pady=15)
            card.grid(row=0, column=i, sticky='nsew', padx=(0 if i == 0 else 5, 5 if i == len(datos)-1 else 7))
            encabezado = tk.Frame(card, bg=fondo)
            encabezado.pack(fill='x')
            etiqueta(encabezado, tit, 10, VIOLET_DARK, True).pack(side='left')
            etiqueta(encabezado, signo, 15, VIOLET_DARK, True).pack(side='right')
            etiqueta(card, str(val), 22, TEXT, True).pack(anchor='w', pady=(8, 4))
            etiqueta(card, pie, 9, MUTED).pack(anchor='w')

    def _panel(self, parent, titulo, desc=''):
        panel = superficie(parent)
        header = tk.Frame(panel, bg=WHITE)
        header.pack(fill='x', padx=19, pady=(17, 10))
        etiqueta(header, titulo, 13, TEXT, True).pack(anchor='w')
        if desc:
            etiqueta(header, desc, 9, MUTED).pack(anchor='w', pady=(3, 0))
        interior = tk.Frame(panel, bg=WHITE)
        interior.pack(fill='both', expand=True, padx=19, pady=(0, 17))
        return panel, interior

    def _tabla(self, parent, columnas, alto=10):
        area = tk.Frame(parent, bg=WHITE)
        area.pack(fill='both', expand=True)
        cols = [c[0] for c in columnas]
        grid = ttk.Treeview(area, columns=cols, show='headings', height=alto,
                            style='Pastel.Treeview', selectmode='browse')
        for key, texto, ancho in columnas:
            grid.heading(key, text=texto)
            grid.column(key, width=ancho, minwidth=65,
                        anchor='e' if key in ('precio', 'cantidad', 'stock', 'minimo', 'vendidos', 'valor') else 'w')
        sb = ttk.Scrollbar(area, command=grid.yview, orient='vertical')
        grid.configure(yscrollcommand=sb.set)
        grid.pack(side='left', fill='both', expand=True)
        sb.pack(side='right', fill='y')
        grid.tag_configure('agotado', foreground=DANGER)
        grid.tag_configure('bajo', foreground='#AE7F38')
        grid.tag_configure('ok', foreground=TEXT)
        return grid

    def _alerta_ejecutar(self, accion):
        try:
            accion()
        except (ValueError, sqlite3.Error, RuntimeError, OSError) as error:
            mensaje = str(error)
            if 'UNIQUE constraint failed' in mensaje:
                mensaje = 'Ese código ya existe. Escribe otro código de producto.'
            messagebox.showerror('No se completó la operación', mensaje, parent=self.root)
            self.estado.set(f'Error: {mensaje}')

    def _seleccion_id(self, grid):
        seleccion = grid.selection()
        if not seleccion:
            messagebox.showwarning('Selecciona un producto', 'Selecciona primero una fila.', parent=self.root)
            return None
        return int(seleccion[0])

    def _estado_ventas(self):
        return 'Prolog activo' if motores.prolog_disponible() else 'Modo básico de Python (sin Prolog)'

    def _obtener_rankings(self):
        try:
            return servicios.ranking_para_pantalla(self.db)
        except RuntimeError as e:
            self.estado.set(f'Haskell no pudo ejecutarse: {e}')
            return self.db.mas_vendidos(100), 'SQLite (error ejecutando Haskell)'

    def _obtener_estados(self):
        try:
            return servicios.estados_para_pantalla(self.db)
        except RuntimeError as e:
            self.estado.set(f'Prolog no pudo ejecutarse: {e}')
            ps = self.db.productos()
            return [{**p, 'estado': 'agotado' if p['existencias'] == 0 else
                     'bajo' if p['existencias'] <= p['minimo'] else 'disponible'}
                    for p in ps], 'Python (error ejecutando Prolog)'

    def _ranking_lista(self, parent, ventas, max_items=5):
        if not ventas:
            etiqueta(parent, 'Todavía no hay ventas registradas.', 11, MUTED).pack(anchor='w', pady=25)
            boton(parent, 'Registrar primera venta', self.ver_ventas, LILAC, VIOLET_DARK).pack(anchor='w')
            return
        mayor = max(max(int(x['unidades_vendidas']) for x in ventas), 1)
        tonos = [VIOLET, '#B89EE0', '#85C5BD', '#E6A9C1', '#A3BAEA']
        for i, p in enumerate(ventas[:max_items]):
            line = tk.Frame(parent, bg=WHITE)
            line.pack(fill='x', pady=(2, 11))
            etiqueta(line, f'{i+1:02d}', 10, VIOLET, True, width=3).pack(side='left', anchor='n')
            detalle = tk.Frame(line, bg=WHITE)
            detalle.pack(side='left', fill='both', expand=True, padx=(3, 6))
            etiqueta(detalle, p['nombre'], 10, TEXT, True, anchor='w').pack(fill='x')
            barra = tk.Frame(detalle, bg=LILAC_LIGHT, height=7)
            barra.pack(fill='x', pady=(8, 0))
            tk.Frame(barra, bg=tonos[i % len(tonos)], height=7).place(
                relx=0, rely=0, relheight=1, relwidth=min(1, p['unidades_vendidas'] / mayor))
            etiqueta(line, f"{p['unidades_vendidas']} uds.", 9, VIOLET_DARK, True).pack(side='right')

    def ver_inicio(self):
        self._pagina('inicio', 'Panel principal', 'Controla existencias, ventas y productos de tu negocio.')
        r = self.db.resumen()
        banner = tk.Frame(self.body, bg=VIOLET_DARK, padx=19, pady=15)
        banner.pack(fill='x', padx=(0, 12), pady=(0, 16))
        etiqueta(banner, '✦  Sistema de Control de Inventario', 15, WHITE, True).pack(anchor='w')
        etiqueta(banner,
                  'Organiza tus productos, controla las ventas y evita quedarte sin mercancía.',
                  10, '#F0EAFD').pack(anchor='w', pady=(3, 0))
        self._tarjetas([
            ('Productos', r['productos'], LILAC, '▦', 'En tu catálogo'),
            ('Ventas acumuladas', dinero(r['ventas_centavos']), MINT, '↗', 'Monto registrado'),
            ('Stock bajo', r['bajos'], PEACH, '!', 'Necesitan reposición'),
            ('Agotados', r['agotados'], PINK, '×', 'Sin existencias'),
        ])
        ventas, fuente_ranking = self._obtener_rankings()
        todos, fuente_estados = self._obtener_estados()
        agotados = [p for p in todos if p['estado'] == 'agotado']
        centro = tk.Frame(self.body, bg=BG)
        centro.pack(fill='x', padx=(0, 12), pady=(0, 18))
        centro.grid_columnconfigure(0, weight=3, uniform='dashboard')
        centro.grid_columnconfigure(1, weight=2, uniform='dashboard')
        pl, izq = self._panel(centro, '★  Productos más vendidos', 'Ordenados por unidades vendidas · ' + ('Haskell' if fuente_ranking.startswith('Haskell') else 'SQLite básico'))
        pl.grid(row=0, column=0, sticky='nsew', padx=(0, 9))
        self._ranking_lista(izq, ventas)
        pr, der = self._panel(centro, '◉  Productos agotados', 'Clasificación: ' + ('Prolog' if fuente_estados.startswith('Prolog') else 'Python básico'))
        pr.grid(row=0, column=1, sticky='nsew', padx=(9, 0))
        if agotados:
            for p in agotados[:5]:
                f = tk.Frame(der, bg=PINK, padx=10, pady=11)
                f.pack(fill='x', pady=(0, 9))
                etiqueta(f, p['nombre'], 10, TEXT, True).pack(side='left')
                etiqueta(f, '0 unidades', 9, DANGER, True).pack(side='right')
        else:
            etiqueta(der, 'No tienes productos agotados. ✦', 10, TEAL, True).pack(anchor='w', pady=16)
        boton(der, 'Ver todas las alertas', self.ver_alertas, LILAC, VIOLET_DARK, pequeno=True).pack(anchor='w', pady=(5, 1))
        movimientos = self.db.movimientos(7)
        panel, dentro = self._panel(self.body, 'Actividad reciente', 'Entradas, ventas y registros en tu inventario')
        panel.pack(fill='x', padx=(0, 12), pady=(0, 20))
        tabla = self._tabla(dentro, [('fecha', 'Fecha', 145), ('tipo', 'Movimiento', 120),
                                    ('nombre', 'Producto', 235), ('cantidad', 'Unidades', 90)], 6)
        for m in movimientos:
            tabla.insert('', 'end', values=(m['fecha'][:16].replace('T', ' '),
                         m['tipo'].capitalize(), m['producto'], m['cantidad']))
        self.origen.configure(text=('Prolog activo' if motores.prolog_disponible() else 'Prolog pendiente') + '  ·  ' +
                              ('Haskell activo' if motores.haskell_disponible() else 'Haskell pendiente'))

    def ver_productos(self):
        self._pagina('productos', 'Mis productos', 'Administra el catálogo, precios y existencias.')
        barra = tk.Frame(self.body, bg=BG)
        barra.pack(fill='x', padx=(0, 12), pady=(0, 14))
        etiqueta(barra, 'Buscar producto:', 10, MUTED).pack(side='left', padx=(0, 8))
        buscar = tk.StringVar()
        campo = tk.Entry(barra, textvariable=buscar, font=(FONT, 11), bg=WHITE, fg=TEXT,
                         bd=0, highlightthickness=1, highlightbackground=BORDER, insertbackground=TEXT)
        campo.pack(side='left', padx=(0, 9), ipady=9, fill='x', expand=True)
        boton(barra, '+ Nuevo producto', lambda: self._form_producto(), VIOLET).pack(side='right', padx=(8, 0))
        boton(barra, 'Editar', lambda: self._con_producto(tabla, self._form_producto), LILAC, VIOLET_DARK).pack(side='right', padx=(8, 0))
        boton(barra, 'Eliminar', lambda: self._con_producto(tabla, self._borrar), PINK, DANGER).pack(side='right')
        panel, interior = self._panel(self.body, 'Catálogo de mercancía', 'Doble clic en un producto para modificarlo')
        panel.pack(fill='both', expand=True, padx=(0, 12), pady=(0, 20))
        tabla = self._tabla(interior, [('codigo', 'Código', 85), ('nombre', 'Producto', 180),
                                      ('categoria', 'Categoría', 118), ('precio', 'Precio', 92),
                                      ('stock', 'Stock', 70), ('minimo', 'Mínimo', 78),
                                      ('estado', 'Estado', 110)], 14)

        def llenar(*_):
            tabla.delete(*tabla.get_children())
            q = buscar.get().strip().casefold()
            for p in self.db.productos():
                if q and q not in f"{p['codigo']} {p['nombre']} {p['categoria']}".casefold():
                    continue
                estado = 'Agotado' if p['existencias'] == 0 else 'Stock bajo' if p['existencias'] <= p['minimo'] else 'Disponible'
                tag = 'agotado' if estado == 'Agotado' else 'bajo' if estado == 'Stock bajo' else 'ok'
                tabla.insert('', 'end', iid=str(p['id']), tags=(tag,),
                             values=(p['codigo'], p['nombre'], p['categoria'], dinero(p['precio_centavos']),
                                     p['existencias'], p['minimo'], estado))
        buscar.trace_add('write', llenar)
        llenar()
        tabla.bind('<Double-1>', lambda _: self._con_producto(tabla, self._form_producto))

    def _con_producto(self, tabla, funcion):
        ident = self._seleccion_id(tabla)
        if ident is not None:
            funcion(ident)

    def _form_producto(self, ident=None):
        item = self.db.producto(ident) if ident else None
        dlg = tk.Toplevel(self.root)
        dlg.title('Editar producto' if item else 'Nuevo producto')
        dlg.geometry('460x570' if not item else '460x520')
        dlg.resizable(False, False)
        dlg.configure(bg=BG)
        dlg.transient(self.root)
        dlg.grab_set()
        etiqueta(dlg, 'Editar producto' if item else 'Nuevo producto', 21, VIOLET_DARK, True).pack(anchor='w', padx=27, pady=(25, 11))
        campos = [('Código', 'codigo', item['codigo'] if item else ''),
                  ('Nombre', 'nombre', item['nombre'] if item else ''),
                  ('Categoría', 'categoria', item['categoria'] if item else 'Abarrotes'),
                  ('Precio en pesos', 'precio', f"{item['precio_centavos'] / 100:.2f}" if item else ''),
                  ('Stock mínimo', 'minimo', str(item['minimo']) if item else '5')]
        if not item:
            campos.append(('Existencias iniciales', 'existencias', '0'))
        cajas = {}
        for titulo, key, valor in campos:
            etiqueta(dlg, titulo, 10, MUTED, True).pack(anchor='w', padx=27, pady=(6, 3))
            e = tk.Entry(dlg, font=(FONT, 11), bg=WHITE, fg=TEXT, bd=0,
                         insertbackground=TEXT, highlightbackground=BORDER, highlightthickness=1)
            e.insert(0, valor)
            e.pack(fill='x', padx=27, ipady=8)
            cajas[key] = e
        if item:
            etiqueta(dlg, 'El stock se modifica desde Entradas y Ventas.', 9, MUTED).pack(anchor='w', padx=27, pady=(10, 0))

        def guardar():
            def accion():
                datos = {k: e.get() for k, e in cajas.items()}
                precio = centavos_desde_texto(datos['precio'])
                minimo = entero(datos['minimo'], 'Stock mínimo')
                if item:
                    self.db.editar_producto(ident, datos['codigo'], datos['nombre'], datos['categoria'], precio, minimo)
                else:
                    stock = entero(datos['existencias'], 'Existencias iniciales')
                    self.db.crear_producto(datos['codigo'], datos['nombre'], datos['categoria'], precio, stock, minimo)
                dlg.destroy()
                self.estado.set('Producto guardado correctamente.')
                self.ver_productos()
            self._alerta_ejecutar(accion)
        boton(dlg, 'Guardar producto', guardar).pack(fill='x', padx=27, pady=(20, 0))
        dlg.bind('<Return>', lambda _: guardar())
        cajas['codigo'].focus_set()

    def _borrar(self, ident):
        p = self.db.producto(ident)
        if p and messagebox.askyesno('Eliminar producto',
                                     f"¿Dar de baja «{p['nombre']}»?\nSe conservará el historial de ventas.",
                                     parent=self.root):
            self._alerta_ejecutar(lambda: self.db.eliminar_producto(ident))
            self.ver_productos()

    def _movimiento(self, tipo):
        venta = tipo == 'VENTA'
        self._pagina('ventas' if venta else 'entradas',
                     'Registrar una venta' if venta else 'Entrada de mercancía',
                     'Descuenta existencias y valida con reglas de Prolog.' if venta else
                     'Registra los productos que llegaron a tu negocio.')
        panel, cont = self._panel(self.body, 'Nueva venta' if venta else 'Nuevo ingreso',
                                  'La información se guardará automáticamente en SQLite')
        panel.pack(fill='x', padx=(0, 12), pady=(0, 20))
        etiqueta(cont, 'Producto', 10, MUTED, True).pack(anchor='w', pady=(2, 5))
        productos = self.db.productos()
        textos = [f"{p['codigo']}  ·  {p['nombre']}    (stock: {p['existencias']})" for p in productos]
        combo = ttk.Combobox(cont, values=textos, state='readonly', style='Pastel.TCombobox', font=(FONT, 11))
        combo.pack(fill='x', pady=(0, 16), ipady=2)
        if textos:
            combo.current(0)
        fila = tk.Frame(cont, bg=WHITE)
        fila.pack(fill='x', pady=(0, 12))
        etiqueta(fila, 'Cantidad:', 10, MUTED, True).pack(side='left', padx=(0, 10))
        cantidad = tk.Entry(fila, width=10, font=(FONT, 11), bg=BG, fg=TEXT, bd=0,
                            insertbackground=TEXT, highlightbackground=BORDER, highlightthickness=1)
        cantidad.insert(0, '1')
        cantidad.pack(side='left', ipady=8, padx=(0, 15))

        def registrar():
            def accion():
                index = combo.current()
                if index < 0:
                    raise ValueError('Selecciona un producto antes de registrar el movimiento.')
                p = productos[index]
                n = entero(cantidad.get(), 'Cantidad', minimo=1)
                if venta:
                    autorizado, motor, msg = servicios.autorizar_y_vender(self.db, p['id'], n)
                    if not autorizado:
                        messagebox.showwarning('Venta rechazada', msg + '\n\nMotor: ' + motor, parent=self.root)
                        self.estado.set('Venta rechazada · ' + motor)
                        return
                    messagebox.showinfo('Venta registrada', f'Venta de {n} unidad(es) de {p["nombre"]}.\n\n{motor}', parent=self.root)
                    self.estado.set('Venta correcta · ' + motor)
                else:
                    self.db.entrada(p['id'], n)
                    messagebox.showinfo('Entrada registrada', f'Se agregaron {n} unidades de {p["nombre"]}.', parent=self.root)
                    self.estado.set('Mercancía agregada correctamente.')
                self._movimiento(tipo)
            self._alerta_ejecutar(accion)

        boton(fila, 'Confirmar venta' if venta else 'Agregar existencias', registrar).pack(side='left')
        info = ('Motor disponible: ' + self._estado_ventas()) if venta else 'Entradas guardadas con Python + SQLite.'
        etiqueta(cont, info, 9, TEAL if (venta and motores.prolog_disponible()) else MUTED).pack(anchor='w', pady=(0, 1))
        panel2, lista = self._panel(self.body, 'Historial de ' + ('ventas' if venta else 'entradas'))
        panel2.pack(fill='both', expand=True, padx=(0, 12), pady=(0, 20))
        tabla = self._tabla(lista, [('fecha', 'Fecha', 180), ('producto', 'Producto', 240),
                                    ('cantidad', 'Cantidad', 100), ('valor', 'Importe', 130)], 11)
        for m in self.db.movimientos(250):
            if m['tipo'] == tipo:
                tabla.insert('', 'end', values=(m['fecha'][:16].replace('T', ' '), m['producto'],
                                                m['cantidad'], dinero(m['cantidad'] * m['precio_centavos'])))

    def ver_entradas(self):
        self._movimiento('ENTRADA')

    def ver_ventas(self):
        self._movimiento('VENTA')

    def ver_alertas(self):
        self._pagina('alertas', 'Alertas de existencias', 'Detecta artículos agotados y los que necesitas reabastecer.')
        todos, motor = self._obtener_estados()
        agotados = [p for p in todos if p['estado'] == 'agotado']
        bajos = [p for p in todos if p['estado'] == 'bajo']
        self._tarjetas([('Agotados', len(agotados), PINK, '×', 'Reposición urgente'),
                        ('Stock bajo', len(bajos), PEACH, '!', 'Por debajo del mínimo'),
                        ('Disponibles', len(todos) - len(agotados) - len(bajos), MINT, '✓', 'Existencias suficientes')])
        etiqueta(self.body, 'Motor de clasificación: ' + motor, 10, TEAL if motor.startswith('Prolog') else MUTED, True).pack(anchor='w', pady=(0, 14))
        panel, cont = self._panel(self.body, 'Productos que requieren atención',
                                  'Reglas de Prolog: stock = 0 → agotado; stock ≤ mínimo → stock bajo')
        panel.pack(fill='both', expand=True, padx=(0, 12), pady=(0, 20))
        tabla = self._tabla(cont, [('codigo','Código',100), ('nombre','Producto',220),
                                   ('stock','Stock',90), ('minimo','Mínimo',100), ('estado','Estado',140)], 12)
        for p in agotados + bajos:
            tabla.insert('', 'end', values=(p['codigo'], p['nombre'], p['existencias'],
                                           p['minimo'], 'AGOTADO' if p['estado'] == 'agotado' else 'STOCK BAJO'),
                         tags=(p['estado'] if p['estado'] == 'agotado' else 'bajo',))
        if not (agotados or bajos):
            etiqueta(cont, '¡Todo en orden! No hay alertas de inventario.', 10, TEAL, True).pack(anchor='w', pady=12)
        boton(self.body, '+ Registrar entrada de mercancía', self.ver_entradas).pack(anchor='w', pady=(0, 20))

    def ver_reportes(self):
        self._pagina('reportes', 'Reportes y estadísticas', 'Analiza el valor de la mercancía y los artículos más vendidos.')
        try:
            r, motor = servicios.resumen_para_pantalla(self.db)
        except RuntimeError as ex:
            r, motor = self.db.resumen(), 'SQLite (Haskell no pudo ejecutarse)'
            self.estado.set(str(ex))
        ranking, fuente = self._obtener_rankings()
        self._tarjetas([
            ('Valor del inventario', dinero(r['valor_centavos']), LILAC, '$', 'Mercancía disponible'),
            ('Unidades en stock', r['unidades'], BLUE, '▦', 'Existencias totales'),
            ('Ventas acumuladas', dinero(r['ventas_centavos']), MINT, '↗', 'Ventas registradas'),
            ('Agotados', r['agotados'], PINK, '×', 'Sin existencias'),
        ])
        etiqueta(self.body, f'Resumen: {motor}    ·    Más vendidos: {fuente}', 9,
                 TEAL if motor.startswith('Haskell') else MUTED).pack(anchor='w', pady=(0, 14))
        panel, cont = self._panel(self.body, 'Ranking de productos más vendidos',
                                  'Se calcula usando movimientos de tipo VENTA y se ordena con Haskell si está instalado')
        panel.pack(fill='both', expand=True, padx=(0, 12), pady=(0, 20))
        tabla = self._tabla(cont, [('puesto', '#', 65), ('nombre', 'Producto', 220),
                                   ('vendidos', 'Unidades vendidas', 130), ('valor', 'Ingresos', 130)], 11)
        for i, p in enumerate(ranking, 1):
            tabla.insert('', 'end', values=(i, p['nombre'], p['unidades_vendidas'], dinero(p['ingresos_centavos'])))
        boton(self.body, 'Actualizar reportes', self.ver_reportes, LILAC, VIOLET_DARK).pack(anchor='w', pady=(0, 20))

    def ver_plf(self):
        self._pagina('plf', 'PLF',
                     'Como funcionan muestras herramientas.')
        pl = motores.prolog_disponible()
        hs = motores.haskell_disponible()
        self._tarjetas([
            ('Prolog', 'ACTIVO' if pl else 'PENDIENTE', MINT if pl else PEACH, '◇', 'Reglas de negocio'),
            ('Haskell', 'ACTIVO' if hs else 'PENDIENTE', MINT if hs else PEACH, 'λ', 'Funciones puras'),
            ('Python', 'ACTIVO', BLUE, 'Py', 'Interfaz y SQLite'),
        ])
        panel, dentro = self._panel(self.body, 'Funciona Prolog y Haskell en SICIN',
                                    'Como funciona:')
        panel.pack(fill='both', expand=True, padx=(0, 12), pady=(0, 20))
        acciones = tk.Frame(dentro, bg=WHITE)
        acciones.pack(fill='x', pady=(0, 13))
        salida = tk.Text(dentro, bg=LILAC_LIGHT, fg=TEXT, bd=0, font=('Consolas', 10),
                         padx=18, pady=17, height=12, wrap='word')
        salida.pack(fill='both', expand=True)

        def mostrar(text):
            salida.configure(state='normal')
            salida.delete('1.0', 'end')
            salida.insert('1.0', text)
            salida.configure(state='disabled')

        def probar_prolog():
            if not motores.prolog_disponible():
                mostrar('SWI-Prolog no está instalado o no aparece en PATH.\n\n'
                        'Para ejecutar las reglas reales, instálalo desde:\n'
                        'https://www.swi-prolog.org/Download.html\n\n'
                        'Archivo del proyecto: logica/reglas.pl\n'
                        'Esta prueba NO se ejecutó; no se trata de Prolog simulado.')
                return
            try:
                a = motores.validar_venta_prolog(3, 2)
                b = motores.validar_venta_prolog(3, 5)
                inventario = motores.estados_prolog(self.db.productos())
                agotados = sum(v == 'agotado' for v in inventario.values())
                mostrar('PROLOG EJECUTADO (programación lógica)\n\n'
                        'Hechos: existen 3 unidades.\n'
                        f'Vender 2 unidades: {"AUTORIZADA" if a else "RECHAZADA"}\n'
                        f'Vender 5 unidades: {"AUTORIZADA" if b else "RECHAZADA"}\n\n'
                        f'Productos clasificados como agotados: {agotados}\n\n'
                        'Reglas: puede_vender/2, estado_producto/3\n'
                        'Archivo: logica/reglas.pl')
            except Exception as ex:
                mostrar('Error al ejecutar Prolog:\n' + str(ex))

        def probar_haskell():
            if not motores.haskell_disponible():
                mostrar('Haskell (runghc) no está instalado o no aparece en PATH.\n\n'
                        'Instala GHCup desde https://www.haskell.org/ghcup/\n'
                        'Archivos: funcional/Reportes.hs, funcional/MasVendidos.hs\n'
                        'Esta prueba NO se ejecutó; no se trata de Haskell simulado.')
                return
            try:
                r = motores.reporte_haskell(self.db.productos())
                ranking = motores.ranking_haskell(self.db.mas_vendidos(100))
                mostrar('HASKELL EJECUTADO (programación funcional)\n\n'
                        f'Productos: {r["productos"]}\n'
                        f'Unidades: {r["unidades"]}\n'
                        f'Valor del inventario: {dinero(r["valor_centavos"])}\n'
                        f'Agotados: {r["agotados"]}\n\n'
                        'Ranking por unidades vendidas:\n' +
                        ('\n'.join(f'  ID {p} → {n} unidades' for p, n in ranking[:6]) or '  Aún no hay ventas') +
                        '\n\nFunciones: filter, map, sum, foldl\', sortBy\n'
                        'Archivos: funcional/Reportes.hs y MasVendidos.hs')
            except Exception as ex:
                mostrar('Error al ejecutar Haskell:\n' + str(ex))

        boton(acciones, 'Ejecutar Prolog', probar_prolog, VIOLET).pack(side='left', padx=(0, 9))
        boton(acciones, 'Ejecutar Haskell', probar_haskell, LILAC, VIOLET_DARK).pack(side='left')
        mostrar('Selecciona una prueba.\n\n'
                '1. Prolog autoriza ventas y clasifica productos agotados.\n'
                '2. Haskell calcula estadísticas y ordena los más vendidos.\n'
                '3. Python crea la interfaz y guarda los movimientos en SQLite.\n\n'
                'Si faltan Prolog o Haskell, el inventario sigue funcionando con Python/SQLite,\n'
                'pero ese modo básico no representa ejecución de los paradigmas.')
        etiqueta(self.body, f'Datos locales: {DEFAULT_DB}', 9, MUTED).pack(anchor='w', pady=(0, 18))


def iniciar():
    try:
        root = tk.Tk()
    except tk.TclError as ex:
        raise SystemExit(f'No fue posible abrir la ventana: {ex}') from ex
    InventarioApp(root)
    root.mainloop()
