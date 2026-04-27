from .database import get_connection
 
 
class ConfigModel:
 
    @staticmethod
    def obtener():
        """Retorna la configuración de la tienda (fila única, id=1)."""
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM configuracion_tienda WHERE id = 1")
        res = cursor.fetchone()
        db.close()
        return res
 
    @staticmethod
    def actualizar(nombre_tienda, whatsapp, mensaje_whatsapp, instagram='', facebook=''):
        """Actualiza la configuración de la tienda."""
        db = get_connection()
        cursor = db.cursor()
        cursor.execute("""
            UPDATE configuracion_tienda
            SET nombre_tienda=%s, whatsapp=%s, mensaje_whatsapp=%s,
                instagram=%s, facebook=%s
            WHERE id = 1
        """, (nombre_tienda, whatsapp, mensaje_whatsapp, instagram, facebook))
        db.commit()
        db.close()