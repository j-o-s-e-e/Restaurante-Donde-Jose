# servicios.py
# Capa 2: conexión con Supabase y operaciones del sistema.
# Trabaja con las clases definidas en modelo.py.

import os
import streamlit as st
from datetime import date
from dotenv import load_dotenv
from supabase import create_client, Client

from modelo import Producto, ItemMenu, MenuDelDia, Cliente, Mozo

load_dotenv()

# Leer credenciales de Streamlit Cloud o del archivo .env local
try:
    SUPABASE_URL = st.secrets.get(
        "SUPABASE_URL",
        os.getenv("SUPABASE_URL")
    )
    SUPABASE_KEY = st.secrets.get(
        "SUPABASE_PUBLISHABLE_KEY",
        os.getenv("SUPABASE_PUBLISHABLE_KEY")
    )
except Exception:
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_PUBLISHABLE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "Configura SUPABASE_URL y SUPABASE_PUBLISHABLE_KEY "
        "en Streamlit Cloud Secrets o en el archivo .env"
    )

db: Client = create_client(SUPABASE_URL, SUPABASE_KEY)



# -------------------- VALIDACIÓN DE DATOS --------------------

def pedir_texto(mensaje):
    while True:
        valor = input(mensaje).strip()
        if valor:
            return valor
        print("El campo no puede estar vacío.")


def pedir_entero(mensaje, minimo=None, maximo=None):
    while True:
        try:
            valor = int(input(mensaje))
            if minimo is not None and valor < minimo:
                print(f"El valor mínimo es {minimo}.")
                continue
            if maximo is not None and valor > maximo:
                print(f"El valor máximo es {maximo}.")
                continue
            return valor
        except ValueError:
            print("Ingresa un número entero válido.")


def pedir_float(mensaje, minimo=0.01):
    while True:
        try:
            valor = float(input(mensaje))
            if valor < minimo:
                print(f"El valor mínimo es {minimo}.")
                continue
            return round(valor, 2)
        except ValueError:
            print("Ingresa un importe válido. Ejemplo: 18.50")


def seleccionar_de_lista(titulo, registros, formato):
    if not registros:
        print(f"No hay registros disponibles: {titulo}")
        return None

    print(f"\n--- {titulo} ---")
    for indice, registro in enumerate(registros, start=1):
        print(f"{indice}. {formato(registro)}")

    opcion = pedir_entero(
        "Selecciona un número (0 para cancelar): ",
        minimo=0,
        maximo=len(registros)
    )
    return None if opcion == 0 else registros[opcion - 1]


# -------------------- CONEXIÓN --------------------

def probar_conexion():
    try:
        db.table("item_menu").select("id").limit(1).execute()
        print("Conexión con Supabase correcta.")
        return True
    except Exception as error:
        print(f"No se pudo consultar Supabase: {error}")
        return False


# -------------------- CONSULTAS --------------------

def listar_categorias():
    return (
        db.table("item_menu")
        .select("*")
        .order("id")
        .execute()
        .data
    )


def listar_productos():
    return (
        db.table("productos")
        .select("*")
        .order("id_prod")
        .execute()
        .data
    )


def listar_menu_dia(fecha_menu=None):
    fecha_menu = fecha_menu or date.today().isoformat()
    return (
        db.table("menu_del_dia")
        .select(
            "id,id_producto,id_item_menu,cantidad_disponible,fecha,"
            "productos(id_prod,nombre,precio),item_menu(id,nombre)"
        )
        .eq("fecha", fecha_menu)
        .order("id")
        .execute()
        .data
    )


def listar_clientes():
    return (
        db.table("clientes")
        .select("*")
        .order("nombre")
        .execute()
        .data
    )


def listar_mozos():
    return (
        db.table("mozos")
        .select("*")
        .order("id_mozo")
        .execute()
        .data
    )


# -------------------- REGISTROS --------------------

def registrar_producto(producto: Producto):
    datos = producto.to_dict()
    datos.pop("id_prod", None)  # ID autogenerado por Supabase
    return db.table("productos").insert(datos).execute().data


def registrar_cliente(cliente: Cliente):
    return db.table("clientes").insert(cliente.to_dict()).execute().data


def registrar_mozo(mozo: Mozo):
    datos = mozo.to_dict()
    datos.pop("id_mozo", None)  # ID autogenerado por Supabase
    return db.table("mozos").insert(datos).execute().data


def registrar_categoria(categoria: ItemMenu):
    datos = categoria.to_dict()
    datos.pop("id", None)
    return db.table("item_menu").insert(datos).execute().data


def asignar_producto_menu(menu: MenuDelDia):
    datos = menu.to_dict()
    datos.pop("id", None)  # ID autogenerado por Supabase
    return db.table("menu_del_dia").insert(datos).execute().data


# -------------------- VENTAS Y REPORTES --------------------

def registrar_venta(dni_cliente, id_mozo, mesa, detalles):
    """
    Registra una venta llamando a la función SQL registrar_venta.
    Cada elemento de detalles debe contener:
    {"id_menu_dia": identificador, "cantidad": unidades}

    La función SQL debe insertar factura y detalles, descontar disponibilidad
    y actualizar las ventas acumuladas del mozo en una sola transacción.
    """
    if not detalles:
        raise ValueError("Agrega al menos un producto a la venta.")

    payload = {
        "p_dni_cliente": str(dni_cliente),
        "p_id_mozo": int(id_mozo),
        "p_mesa": int(mesa),
        "p_items": detalles
    }
    return db.rpc("registrar_venta", payload).execute().data


def listar_facturas():
    return (
        db.table("facturas")
        .select(
            "nro_factura,fecha,dni_cliente,id_mozo,mesa,total,emitida"
        )
        .order("nro_factura", desc=True)
        .execute()
        .data
    )


def listar_detalles_factura(nro_factura):
    return (
        db.table("detalle_venta")
        .select(
            "id,nro_factura,id_menu_dia,cantidad,precio_unitario,subtotal,"
            "menu_del_dia(productos(nombre))"
        )
        .eq("nro_factura", nro_factura)
        .execute()
        .data
    )


def reporte_comisiones():
    return (
        db.table("mozos")
        .select("id_mozo,nombre,turno,ventas_acumuladas")
        .order("nombre")
        .execute()
        .data
    )
