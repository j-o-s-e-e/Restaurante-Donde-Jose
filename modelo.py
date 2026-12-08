# modelo.py
# Capa de modelos del sistema de ventas del restaurante.
# Basado en ModeloActualizado.py y adaptado para trabajar con Supabase.

from datetime import date

COMISION_MOZO = 0.05


class Producto:
    """Representa un plato o bebida del restaurante."""

    def __init__(self, id_prod, nombre, precio):
        self.id_prod = id_prod
        self.nombre = nombre
        self.precio = float(precio)

    def to_dict(self):
        return {
            "id_prod": self.id_prod,
            "nombre": self.nombre,
            "precio": self.precio
        }


class ItemMenu:
    """Representa una categoría del menú."""

    def __init__(self, id, nombre):
        self.id = id
        self.nombre = nombre

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre
        }


class MenuDelDia:
    """Relaciona un producto con una categoría, fecha y cantidad disponible."""

    def __init__(self, id, id_producto, id_item_menu,
                 cantidad_disponible, fecha=None):
        self.id = id
        self.id_producto = id_producto
        self.id_item_menu = id_item_menu
        self.cantidad_disponible = int(cantidad_disponible)
        self.fecha = fecha if fecha else date.today()

    def reducir_cantidad(self, cantidad):
        if cantidad <= 0 or cantidad > self.cantidad_disponible:
            return False

        self.cantidad_disponible -= cantidad
        return True

    def to_dict(self):
        datos = {
            "id_producto": self.id_producto,
            "id_item_menu": self.id_item_menu,
            "cantidad_disponible": self.cantidad_disponible,
            "fecha": self.fecha.isoformat()
        }

        # El ID es autogenerado por Supabase al insertar un nuevo registro.
        if self.id is not None:
            datos["id"] = self.id

        return datos


class Cliente:
    """Representa a una persona que consume en el restaurante."""

    def __init__(self, dni, nombre, tipo_cliente="Regular"):
        self.dni = str(dni)
        self.nombre = nombre
        self.tipo_cliente = tipo_cliente

    def to_dict(self):
        return {
            "dni": self.dni,
            "nombre": self.nombre,
            "tipo_cliente": self.tipo_cliente
        }


class Mozo:
    """Representa al trabajador que atiende las mesas y acumula sus ventas."""

    def __init__(self, id_mozo, nombre, turno, ventas_acumuladas=0.0):
        self.id_mozo = id_mozo
        self.nombre = nombre
        self.turno = turno
        self.ventas_acumuladas = float(ventas_acumuladas)

    def sumar_venta(self, monto_venta):
        if monto_venta > 0:
            self.ventas_acumuladas += float(monto_venta)

    def comision(self):
        return self.ventas_acumuladas * COMISION_MOZO

    def to_dict(self):
        datos = {
            "nombre": self.nombre,
            "turno": self.turno,
            "ventas_acumuladas": self.ventas_acumuladas
        }

        # No enviar el ID cuando Supabase debe generarlo automáticamente.
        if self.id_mozo is not None:
            datos["id_mozo"] = self.id_mozo

        return datos


class DetalleVenta:
    """Representa un producto y su cantidad dentro de una factura."""

    def __init__(self, producto, cantidad, id_menu_dia=None):
        self.producto = producto
        self.cantidad = int(cantidad)
        self.id_menu_dia = id_menu_dia
        self.precio_unitario = float(producto.precio)
        self.precio_total = self.precio_unitario * self.cantidad

    def to_dict(self, nro_factura):
        if self.id_menu_dia is None:
            raise ValueError(
                "Se necesita id_menu_dia para registrar el detalle en Supabase."
            )

        return {
            "nro_factura": nro_factura,
            "id_menu_dia": self.id_menu_dia,
            "cantidad": self.cantidad,
            "precio_unitario": self.precio_unitario
        }


class Factura:
    """Relaciona al cliente, al mozo, la mesa y los detalles de una venta."""

    def __init__(self, nro_factura, cliente, mozo, mesa, fecha=None):
        self.nro_factura = nro_factura
        self.fecha = fecha if fecha else date.today()
        self.cliente = cliente
        self.mozo = mozo
        self.mesa = int(mesa)
        self.lista_detalles = []
        self.total = 0.0
        self.emitida = False

    def agregar_item(self, detalle, menu_dia):
        if self.emitida:
            return False

        if detalle.cantidad <= 0:
            return False

        if menu_dia.fecha != self.fecha:
            return False

        if detalle.producto.id_prod != menu_dia.id_producto:
            return False

        if detalle.id_menu_dia is not None and detalle.id_menu_dia != menu_dia.id:
            return False

        cantidad_pedida = sum(
            item.cantidad for item in self.lista_detalles
            if item.producto.id_prod == detalle.producto.id_prod
        )

        if cantidad_pedida + detalle.cantidad > menu_dia.cantidad_disponible:
            return False

        # Guardamos el ID del registro del menú del día para el detalle en Supabase.
        detalle.id_menu_dia = menu_dia.id
        self.lista_detalles.append(detalle)
        self.total += detalle.precio_total
        return True

    def emitir_factura(self, menu_dia):
        if self.emitida or not self.lista_detalles:
            return False

        # Validar todas las cantidades antes de descontar disponibilidad.
        cantidades = {}

        for item in self.lista_detalles:
            if item.id_menu_dia is None:
                return False

            cantidades[item.id_menu_dia] = (
                cantidades.get(item.id_menu_dia, 0) + item.cantidad
            )

        for id_menu_dia, cantidad in cantidades.items():
            registro = next(
                (registro for registro in menu_dia.values()
                 if registro.id == id_menu_dia),
                None
            )

            if registro is None or registro.fecha != self.fecha:
                return False

            if cantidad > registro.cantidad_disponible:
                return False

        # Descontar disponibilidad una vez que todas las validaciones pasaron.
        for id_menu_dia, cantidad in cantidades.items():
            registro = next(
                registro for registro in menu_dia.values()
                if registro.id == id_menu_dia
            )
            registro.reducir_cantidad(cantidad)

        self.emitida = True
        self.mozo.sumar_venta(self.total)
        return True

    def to_dict(self):
        datos = {
            "fecha": self.fecha.isoformat(),
            "dni_cliente": self.cliente.dni,
            "id_mozo": self.mozo.id_mozo,
            "mesa": self.mesa,
            "total": self.total,
            "emitida": self.emitida
        }

        # nro_factura es autogenerado por Supabase en la tabla facturas.
        if self.nro_factura is not None:
            datos["nro_factura"] = self.nro_factura

        return datos
