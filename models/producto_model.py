from .database import get_connection


class ProductoModel:

    _SELECT_BASE = """
        SELECT p.*,
            (SELECT pf.foto_ruta FROM producto_fotos pf
             WHERE pf.id_producto = p.id_producto AND pf.es_principal = 1
             LIMIT 1) AS foto_principal
        FROM productos p
    """

    @staticmethod
    def obtener_todos():
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(ProductoModel._SELECT_BASE + "ORDER BY p.fecha_registro DESC")
        res = cursor.fetchall()
        db.close()
        return res

    @staticmethod
    def buscar(texto='', categoria=''):
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        query  = ProductoModel._SELECT_BASE + "WHERE 1=1"
        params = []
        if texto:
            query += " AND (p.nombre LIKE %s OR p.referencia LIKE %s OR p.descripcion LIKE %s)"
            like = f"%{texto}%"
            params += [like, like, like]
        if categoria:
            query += " AND p.categoria = %s"
            params.append(categoria)
        query += " ORDER BY p.estado ASC, p.fecha_registro DESC"
        cursor.execute(query, params)
        res = cursor.fetchall()
        db.close()
        return res

    @staticmethod
    def obtener_categorias():
        db = get_connection()
        cursor = db.cursor()
        cursor.execute("""
            SELECT DISTINCT categoria FROM productos
            WHERE categoria IS NOT NULL AND categoria != ''
            ORDER BY categoria
        """)
        res = [row[0] for row in cursor.fetchall()]
        db.close()
        return res

    @staticmethod
    def obtener_por_id(id_producto):
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            ProductoModel._SELECT_BASE + "WHERE p.id_producto = %s", (id_producto,)
        )
        res = cursor.fetchone()
        db.close()
        return res

    @staticmethod
    def obtener_fotos(id_producto):
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM producto_fotos
            WHERE id_producto = %s
            ORDER BY es_principal DESC, orden ASC
        """, (id_producto,))
        res = cursor.fetchall()
        db.close()
        return res

    @staticmethod
    def obtener_fotos_bulk(ids_productos):
        if not ids_productos:
            return {}
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        placeholders = ','.join(['%s'] * len(ids_productos))
        cursor.execute(f"""
            SELECT id_producto, foto_ruta
            FROM producto_fotos
            WHERE id_producto IN ({placeholders})
            ORDER BY id_producto, es_principal DESC, orden ASC
        """, ids_productos)
        rows = cursor.fetchall()
        db.close()
        result = {}
        for row in rows:
            pid = row['id_producto']
            if pid not in result:
                result[pid] = []
            result[pid].append(row['foto_ruta'])
        return result

    @staticmethod
    def insertar(nombre, precio, referencia, descripcion, categoria, estado):
        db = get_connection()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO productos
                (nombre, precio, referencia, descripcion, categoria, estado)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (nombre, precio, referencia, descripcion, categoria, estado))
        db.commit()
        id_nuevo = cursor.lastrowid
        db.close()
        return id_nuevo

    @staticmethod
    def insertar_foto(id_producto, foto_ruta, es_principal=0, orden=0):
        db = get_connection()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO producto_fotos (id_producto, foto_ruta, es_principal, orden)
            VALUES (%s, %s, %s, %s)
        """, (id_producto, foto_ruta, es_principal, orden))
        db.commit()
        db.close()

    @staticmethod
    def eliminar_foto(id_foto):
        db = get_connection()
        cursor = db.cursor()
        cursor.execute("DELETE FROM producto_fotos WHERE id_foto = %s", (id_foto,))
        db.commit()
        db.close()

    @staticmethod
    def editar(id_producto, nombre, precio, referencia, descripcion, categoria, estado):
        db = get_connection()
        cursor = db.cursor()
        cursor.execute("SELECT estado FROM productos WHERE id_producto = %s", (id_producto,))
        actual = cursor.fetchone()
        if actual and actual[0] == 'vendido':
            estado = 'vendido'
        cursor.execute("""
            UPDATE productos
            SET nombre=%s, precio=%s, referencia=%s,
                descripcion=%s, categoria=%s, estado=%s
            WHERE id_producto=%s
        """, (nombre, precio, referencia, descripcion, categoria, estado, id_producto))
        db.commit()
        db.close()

    @staticmethod
    def cambiar_estado(id_producto, nuevo_estado):
        db = get_connection()
        cursor = db.cursor()
        cursor.execute("SELECT estado FROM productos WHERE id_producto = %s", (id_producto,))
        actual = cursor.fetchone()
        if actual and actual[0] == 'vendido':
            db.close()
            return False
        cursor.execute(
            "UPDATE productos SET estado = %s WHERE id_producto = %s",
            (nuevo_estado, id_producto)
        )
        db.commit()
        db.close()
        return True

    @staticmethod
    def eliminar(id_producto):
        db = get_connection()
        cursor = db.cursor()
        try:
            cursor.execute("DELETE FROM productos WHERE id_producto = %s", (id_producto,))
            db.commit()
            return True, "Producto eliminado correctamente."
        except Exception as e:
            db.rollback()
            return False, str(e)
        finally:
            db.close()

    @staticmethod
    def obtener_historial():
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("""
            SELECT h.id_venta, h.precio_vendido, h.fecha_venta,
                   p.nombre, p.referencia, p.categoria,
                   (SELECT pf.foto_ruta FROM producto_fotos pf
                    WHERE pf.id_producto = p.id_producto AND pf.es_principal = 1
                    LIMIT 1) AS foto_principal
            FROM historial_ventas h
            JOIN productos p ON h.id_producto = p.id_producto
            ORDER BY h.fecha_venta DESC
        """)
        res = cursor.fetchall()
        db.close()
        return res