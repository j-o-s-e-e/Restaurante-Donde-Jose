# app.py
# Interfaz web del Sistema de Registro de Ventas del Restaurante.
# Reutiliza las clases de modelo.py y las operaciones de servicios.py.

from datetime import date
import streamlit as st

st.set_page_config(
    page_title="Sistema de Ventas - Restaurante",
    page_icon="🍽️",
    layout="wide"
)

# Importar las capas existentes. Si falta una dependencia o la configuración,
# mostrar un mensaje comprensible en la aplicación.
try:
    from modelo import Producto, Cliente, Mozo, MenuDelDia, COMISION_MOZO
    from servicios import (
        probar_conexion,
        listar_categorias, listar_productos, listar_menu_dia,
        listar_clientes, listar_mozos,
        registrar_producto, registrar_cliente, registrar_mozo,
        asignar_producto_menu, registrar_venta,
        listar_facturas, listar_detalles_factura, reporte_comisiones
    )
except Exception as error:
    st.error("No se pudo iniciar la conexión o importar los módulos del proyecto.")
    st.code(str(error))
    st.info(
        "Comprueba que modelo.py, servicios.py y el archivo .env estén "
        "en la misma carpeta que app.py, y que hayas instalado las librerías."
    )
    st.stop()


# ------------------------- ESTILO Y FUNCIONES AUXILIARES -------------------------

st.title("🍽️ Sistema de Ventas del Restaurante")
st.caption("Administración de productos, menú del día, clientes, ventas y comisiones.")

def mostrar_error(error):
    """Presenta errores de Supabase sin detener toda la aplicación."""
    st.error(f"No se pudo completar la operación: {error}")


def dinero(valor):
    return f"S/ {float(valor or 0):.2f}"


def obtener_menu_hoy():
    return listar_menu_dia(date.today().isoformat())


# ------------------------- CONEXIÓN -------------------------

with st.sidebar:
    st.header("Navegación")
    seccion = st.radio(
        "Selecciona una opción",
        [
            "Inicio",
            "Registrar producto",
            "Registrar cliente",
            "Registrar mozo",
            "Menú del día",
            "Registrar venta",
            "Facturas",
            "Comisiones"
        ]
    )
    st.divider()
    if st.button("Comprobar conexión", use_container_width=True):
        try:
            if probar_conexion():
                st.success("Conexión con Supabase correcta.")
            else:
                st.error("No se pudo conectar con Supabase. Revisa la configuración.")
        except Exception as error:
            mostrar_error(error)

# ------------------------- INICIO -------------------------

if seccion == "Inicio":
    st.subheader("Panel principal")
    try:
        if probar_conexion():
            st.success("Conexión con Supabase activa.")
            productos = listar_productos()
            clientes = listar_clientes()
            mozos = listar_mozos()
            menu = obtener_menu_hoy()

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Productos", len(productos))
            c2.metric("Clientes", len(clientes))
            c3.metric("Mozos", len(mozos))
            c4.metric("Productos en menú hoy", len(menu))

            st.markdown("### Menú disponible para hoy")
            if menu:
                filas = []
                for fila in menu:
                    producto = fila.get("productos") or {}
                    categoria = fila.get("item_menu") or {}
                    filas.append({
                        "Producto": producto.get("nombre", "Sin nombre"),
                        "Categoría": categoria.get("nombre", "Sin categoría"),
                        "Precio": dinero(producto.get("precio")),
                        "Disponibles": fila.get("cantidad_disponible", 0)
                    })
                st.dataframe(filas, use_container_width=True, hide_index=True)
            else:
                st.info("Todavía no hay productos registrados en el menú de hoy.")
        else:
            st.error("No se pudo comprobar la conexión con Supabase.")
    except Exception as error:
        mostrar_error(error)

# ------------------------- REGISTRAR PRODUCTO -------------------------

elif seccion == "Registrar producto":
    st.subheader("Registrar producto")
    with st.form("form_producto", clear_on_submit=True):
        nombre = st.text_input("Nombre del producto")
        precio = st.number_input("Precio (S/)", min_value=0.01, step=0.50, format="%.2f")
        guardar = st.form_submit_button("Guardar producto", use_container_width=True)

    if guardar:
        if not nombre.strip():
            st.warning("Escribe el nombre del producto.")
        else:
            try:
                nuevo = Producto(None, nombre.strip(), precio)
                registrar_producto(nuevo)
                st.success("Producto registrado correctamente.")
            except Exception as error:
                mostrar_error(error)

    with st.expander("Consultar productos registrados"):
        try:
            productos = listar_productos()
            if productos:
                st.dataframe(productos, use_container_width=True, hide_index=True)
            else:
                st.info("No hay productos registrados.")
        except Exception as error:
            mostrar_error(error)

# ------------------------- REGISTRAR CLIENTE -------------------------

elif seccion == "Registrar cliente":
    st.subheader("Registrar cliente")
    with st.form("form_cliente", clear_on_submit=True):
        dni = st.text_input("DNI (8 dígitos)", max_chars=8)
        nombre = st.text_input("Nombre completo")
        tipo = st.selectbox("Tipo de cliente", ["Regular", "VIP"])
        guardar = st.form_submit_button("Guardar cliente", use_container_width=True)

    if guardar:
        if not dni.isdigit() or len(dni) != 8:
            st.warning("El DNI debe contener exactamente 8 dígitos.")
        elif not nombre.strip():
            st.warning("Escribe el nombre del cliente.")
        else:
            try:
                nuevo = Cliente(dni, nombre.strip(), tipo)
                registrar_cliente(nuevo)
                st.success("Cliente registrado correctamente.")
            except Exception as error:
                mostrar_error(error)

    with st.expander("Consultar clientes registrados"):
        try:
            clientes = listar_clientes()
            if clientes:
                st.dataframe(clientes, use_container_width=True, hide_index=True)
            else:
                st.info("No hay clientes registrados.")
        except Exception as error:
            mostrar_error(error)

# ------------------------- REGISTRAR MOZO -------------------------

elif seccion == "Registrar mozo":
    st.subheader("Registrar mozo")
    with st.form("form_mozo", clear_on_submit=True):
        nombre = st.text_input("Nombre del mozo")
        turno = st.selectbox("Turno", ["Mañana", "Tarde", "Noche"])
        guardar = st.form_submit_button("Guardar mozo", use_container_width=True)

    if guardar:
        if not nombre.strip():
            st.warning("Escribe el nombre del mozo.")
        else:
            try:
                nuevo = Mozo(None, nombre.strip(), turno)
                registrar_mozo(nuevo)
                st.success("Mozo registrado correctamente.")
            except Exception as error:
                mostrar_error(error)

    with st.expander("Consultar mozos registrados"):
        try:
            mozos = listar_mozos()
            if mozos:
                st.dataframe(mozos, use_container_width=True, hide_index=True)
            else:
                st.info("No hay mozos registrados.")
        except Exception as error:
            mostrar_error(error)

# ------------------------- MENÚ DEL DÍA -------------------------

elif seccion == "Menú del día":
    st.subheader("Agregar producto al menú del día")
    try:
        productos = listar_productos()
        categorias = listar_categorias()

        if not productos:
            st.warning("Primero registra productos.")
        elif not categorias:
            st.warning("No hay categorías. Ejecuta la carga inicial de script.py o crea las categorías en Supabase.")
        else:
            mapa_productos = {p["id_prod"]: p for p in productos}
            mapa_categorias = {c["id"]: c for c in categorias}

            with st.form("form_menu"):
                id_producto = st.selectbox(
                    "Producto",
                    list(mapa_productos.keys()),
                    format_func=lambda x: (
                        f'{mapa_productos[x]["nombre"]} - '
                        f'{dinero(mapa_productos[x]["precio"])}'
                    )
                )
                id_categoria = st.selectbox(
                    "Categoría",
                    list(mapa_categorias.keys()),
                    format_func=lambda x: mapa_categorias[x]["nombre"]
                )
                cantidad = st.number_input("Cantidad disponible", min_value=0, step=1)
                guardar = st.form_submit_button("Agregar al menú", use_container_width=True)

            if guardar:
                try:
                    nuevo_menu = MenuDelDia(
                        None, id_producto, id_categoria, int(cantidad)
                    )
                    asignar_producto_menu(nuevo_menu)
                    st.success("Producto agregado al menú del día.")
                except Exception as error:
                    mostrar_error(error)

        st.markdown("### Menú registrado para hoy")
        menu_hoy = obtener_menu_hoy()
        if menu_hoy:
            filas = []
            for fila in menu_hoy:
                producto = fila.get("productos") or {}
                categoria = fila.get("item_menu") or {}
                filas.append({
                    "ID": fila.get("id"),
                    "Producto": producto.get("nombre", "Sin nombre"),
                    "Categoría": categoria.get("nombre", "Sin categoría"),
                    "Precio": dinero(producto.get("precio")),
                    "Cantidad disponible": fila.get("cantidad_disponible", 0),
                    "Fecha": fila.get("fecha")
                })
            st.dataframe(filas, use_container_width=True, hide_index=True)
        else:
            st.info("No hay productos en el menú de hoy.")
    except Exception as error:
        mostrar_error(error)

# ------------------------- REGISTRAR VENTA -------------------------

elif seccion == "Registrar venta":
    st.subheader("Registrar una venta")
    try:
        clientes = listar_clientes()
        mozos = listar_mozos()
        menu = obtener_menu_hoy()

        if not clientes:
            st.warning("Primero debes registrar al menos un cliente.")
        elif not mozos:
            st.warning("Primero debes registrar al menos un mozo.")
        elif not menu:
            st.warning("No hay productos en el menú de hoy.")
        else:
            clientes_map = {c["dni"]: c for c in clientes}
            mozos_map = {m["id_mozo"]: m for m in mozos}
            menu_disponible = [
                f for f in menu if int(f.get("cantidad_disponible", 0)) > 0
            ]
            menu_map = {f["id"]: f for f in menu_disponible}

            if not menu_disponible:
                st.warning("No hay productos con disponibilidad.")
            else:
                with st.form("form_venta"):
                    dni_cliente = st.selectbox(
                        "Cliente",
                        list(clientes_map.keys()),
                        format_func=lambda x: (
                            f'{clientes_map[x]["nombre"]} - DNI: {x}'
                        )
                    )
                    id_mozo = st.selectbox(
                        "Mozo",
                        list(mozos_map.keys()),
                        format_func=lambda x: (
                            f'{mozos_map[x]["nombre"]} - {mozos_map[x]["turno"]}'
                        )
                    )
                    mesa = st.number_input("Número de mesa", min_value=1, step=1)
                    st.markdown("#### Productos de la venta")
                    cantidades = {}
                    for fila in menu_disponible:
                        producto = fila.get("productos") or {}
                        etiqueta = (
                            f'{producto.get("nombre", "Producto")} | '
                            f'{dinero(producto.get("precio"))} | '
                            f'Disponibles: {fila["cantidad_disponible"]}'
                        )
                        cantidades[fila["id"]] = st.number_input(
                            etiqueta,
                            min_value=0,
                            max_value=int(fila["cantidad_disponible"]),
                            value=0,
                            step=1,
                            key=f'cantidad_venta_{fila["id"]}'
                        )
                    confirmar = st.form_submit_button(
                        "Registrar venta", use_container_width=True
                    )

                if confirmar:
                    detalles = [
                        {"id_menu_dia": int(id_menu), "cantidad": int(cantidad)}
                        for id_menu, cantidad in cantidades.items()
                        if int(cantidad) > 0
                    ]
                    if not detalles:
                        st.warning("Selecciona al menos un producto.")
                    else:
                        try:
                            respuesta = registrar_venta(
                                dni_cliente, int(id_mozo), int(mesa), detalles
                            )
                            st.success("¡Venta registrada correctamente!")
                            st.write("Respuesta de Supabase:")
                            st.json(respuesta)
                            st.info(
                                "La función SQL registrar_venta debe guardar la "
                                "factura y sus detalles, descontar la disponibilidad "
                                "y actualizar las ventas acumuladas del mozo."
                            )
                        except Exception as error:
                            mostrar_error(error)
    except Exception as error:
        mostrar_error(error)

# ------------------------- FACTURAS -------------------------

elif seccion == "Facturas":
    st.subheader("Facturas registradas")
    try:
        facturas = listar_facturas()
        if not facturas:
            st.info("Todavía no hay facturas registradas.")
        else:
            st.dataframe(facturas, use_container_width=True, hide_index=True)
            opciones = {f["nro_factura"]: f for f in facturas}
            nro = st.selectbox(
                "Selecciona una factura para ver el detalle",
                list(opciones.keys()),
                format_func=lambda x: (
                    f'N.º {x} | DNI: {opciones[x]["dni_cliente"]} | '
                    f'Total: {dinero(opciones[x]["total"])}'
                )
            )
            if st.button("Consultar detalle", use_container_width=True):
                detalles = listar_detalles_factura(nro)
                if detalles:
                    filas = []
                    for detalle in detalles:
                        relacion = detalle.get("menu_del_dia") or {}
                        producto = relacion.get("productos") or {}
                        filas.append({
                            "Producto": producto.get("nombre", "Producto"),
                            "Cantidad": detalle.get("cantidad"),
                            "Precio unitario": dinero(detalle.get("precio_unitario")),
                            "Subtotal": dinero(detalle.get("subtotal"))
                        })
                    st.dataframe(filas, use_container_width=True, hide_index=True)
                else:
                    st.info("Esta factura no tiene detalles registrados.")
    except Exception as error:
        mostrar_error(error)

# ------------------------- COMISIONES -------------------------

elif seccion == "Comisiones":
    st.subheader("Reporte de comisiones de mozos")
    st.caption(f"Comisión aplicada: {COMISION_MOZO * 100:.0f}%")
    try:
        registros = reporte_comisiones()
        if not registros:
            st.info("No hay mozos registrados.")
        else:
            filas = []
            total_ventas = 0.0
            total_comisiones = 0.0

            for registro in registros:
                ventas = float(registro.get("ventas_acumuladas") or 0)
                comision = ventas * COMISION_MOZO
                total_ventas += ventas
                total_comisiones += comision
                filas.append({
                    "ID": registro.get("id_mozo"),
                    "Mozo": registro.get("nombre"),
                    "Turno": registro.get("turno"),
                    "Ventas acumuladas": dinero(ventas),
                    "Comisión (5%)": dinero(comision)
                })

            st.dataframe(filas, use_container_width=True, hide_index=True)
            c1, c2 = st.columns(2)
            c1.metric("Total de ventas acumuladas", dinero(total_ventas))
            c2.metric("Total de comisiones", dinero(total_comisiones))
    except Exception as error:
        mostrar_error(error)

st.divider()
st.caption("Sistema académico de registro de ventas de restaurante · Python + Streamlit + Supabase")
