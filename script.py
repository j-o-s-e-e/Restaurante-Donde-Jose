# script.py
# Carga inicial de categorías, productos y menú del día.
# Los datos de ejemplo se basan en ModeloActualizado.py.
# Puede ejecutarse más de una vez: comprueba los registros antes de insertarlos.

from datetime import date

from modelo import ItemMenu, Producto, MenuDelDia
from servicios import (
    probar_conexion, listar_categorias, listar_productos,
    listar_menu_dia, registrar_categoria, registrar_producto,
    asignar_producto_menu
)


def ejecutar_carga_inicial():
    print("\n========== CARGA INICIAL DEL RESTAURANTE ==========")

    if not probar_conexion():
        print("No se ejecutó la carga porque no hay conexión con Supabase.")
        return

    # 1. Categorías que aparecen en ModeloActualizado.py.
    nombres_categorias = [
        "Entrada",
        "Sopa",
        "Plato de fondo",
        "Bebida",
        "Postre"
    ]

    categorias = listar_categorias()
    mapa_categorias = {c["nombre"].strip().lower(): c for c in categorias}

    for nombre in nombres_categorias:
        clave = nombre.lower()
        if clave not in mapa_categorias:
            try:
                categoria = ItemMenu(None, nombre)
                registrar_categoria(categoria)
                print(f"Categoría creada: {nombre}")
            except Exception as error:
                print(f"No se pudo crear la categoría {nombre}: {error}")

    # Volver a consultar para obtener los IDs asignados por Supabase.
    categorias = listar_categorias()
    mapa_categorias = {c["nombre"].strip().lower(): c for c in categorias}

    # 2. Productos del ejemplo ModeloActualizado.py.
    productos_ejemplo = [
        ("Ensalada", 8.00, "Entrada", 20),
        ("Sopa criolla", 10.00, "Sopa", 15),
        ("Lomo saltado", 18.00, "Plato de fondo", 30),
        ("Chicha morada", 5.00, "Bebida", 40),
        ("Mazamorra", 6.00, "Postre", 12)
    ]

    productos_actuales = listar_productos()
    mapa_productos = {p["nombre"].strip().lower(): p for p in productos_actuales}

    for nombre, precio, categoria, cantidad in productos_ejemplo:
        clave = nombre.lower()

        if clave not in mapa_productos:
            try:
                producto = Producto(None, nombre, precio)
                registrar_producto(producto)
                print(f"Producto creado: {nombre}")
            except Exception as error:
                print(f"No se pudo crear el producto {nombre}: {error}")

    # Volver a consultar para obtener los IDs autogenerados.
    productos_actuales = listar_productos()
    mapa_productos = {p["nombre"].strip().lower(): p for p in productos_actuales}

    # 3. Asignar cada producto a su categoría en el menú de hoy.
    fecha_hoy = date.today().isoformat()
    menu_actual = listar_menu_dia(fecha_hoy)
    productos_ya_en_menu = {fila["id_producto"] for fila in menu_actual}

    for nombre, precio, categoria, cantidad in productos_ejemplo:
        producto = mapa_productos.get(nombre.lower())
        item_categoria = mapa_categorias.get(categoria.lower())

        if not producto or not item_categoria:
            print(f"No se pudo preparar {nombre}: falta producto o categoría.")
            continue

        if producto["id_prod"] in productos_ya_en_menu:
            print(f"Ya existe en el menú de hoy: {nombre}")
            continue

        try:
            registro_menu = MenuDelDia(
                None,
                producto["id_prod"],
                item_categoria["id"],
                cantidad
            )
            asignar_producto_menu(registro_menu)
            print(f"Agregado al menú de hoy: {nombre} ({cantidad} unidades)")
        except Exception as error:
            print(f"No se pudo agregar {nombre} al menú: {error}")

    print("\nCarga inicial finalizada.")
    print("Revisa las tablas item_menu, productos y menu_del_dia en Supabase.")


if __name__ == "__main__":
    ejecutar_carga_inicial()
