from .database import get_connection
from werkzeug.security import generate_password_hash, check_password_hash
 
 
class UsuarioModel:
 
    @staticmethod
    def buscar_por_username(username):
        """Busca un usuario por su username. Retorna dict o None."""
        db = get_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM usuarios WHERE username = %s AND activo = 1", (username,)
        )
        res = cursor.fetchone()
        db.close()
        return res
 
    @staticmethod
    def verificar_password(usuario_dict, password_plano):
        """Verifica la contraseña ingresada contra el hash guardado."""
        return check_password_hash(usuario_dict['password'], password_plano)
 
    @staticmethod
    def crear_admin(username, password, email):
        """Crea un nuevo usuario administrador con contraseña cifrada."""
        db = get_connection()
        cursor = db.cursor()
        hashed = generate_password_hash(password)
        try:
            cursor.execute("""
                INSERT INTO usuarios (username, password, email, rol)
                VALUES (%s, %s, %s, 'admin')
            """, (username, hashed, email))
            db.commit()
            return True, "Admin creado correctamente."
        except Exception as e:
            db.rollback()
            return False, str(e)
        finally:
            db.close()
 
    @staticmethod
    def cambiar_password(id_usuario, nueva_password):
        """Cambia la contraseña de un usuario (la cifra antes de guardar)."""
        db = get_connection()
        cursor = db.cursor()
        hashed = generate_password_hash(nueva_password)
        cursor.execute(
            "UPDATE usuarios SET password = %s WHERE id_usuario = %s",
            (hashed, id_usuario)
        )
        db.commit()
        db.close()