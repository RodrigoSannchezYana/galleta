import os
from werkzeug.utils import secure_filename
from models.producto_model import ProductoModel

BASE_DIR      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}
# Tipos MIME reales permitidos
ALLOWED_MIMES = {
    'image/jpeg', 'image/png', 'image/webp',
    'image/gif', 'image/jpg'
}
MAX_SIZE_MB = 5

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


def _extension_permitida(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def _tipo_real_permitido(foto):
    """Verifica el tipo MIME real del archivo, no solo la extensión."""
    try:
        import magic
        foto.seek(0)
        mime = magic.from_buffer(foto.read(2048), mime=True)
        foto.seek(0)
        return mime in ALLOWED_MIMES
    except ImportError:
        # Si python-magic no está instalado, pasar solo con extensión
        foto.seek(0)
        return True


def _tamano_permitido(foto):
    foto.seek(0, 2)
    size = foto.tell()
    foto.seek(0)
    return size <= MAX_SIZE_MB * 1024 * 1024


def _guardar_foto(foto):
    filename = secure_filename(foto.filename)
    foto.save(os.path.join(UPLOAD_FOLDER, filename))
    return filename


def gestionar_subida(request):
    nombre      = request.form.get('nombre', '').strip()
    precio      = request.form.get('precio', '0')
    referencia  = request.form.get('referencia', '').strip()
    descripcion = request.form.get('descripcion', '').strip()
    categoria   = request.form.get('categoria', '').strip()
    estado      = request.form.get('estado', 'disponible')

    foto_principal = request.files.get('foto_principal')
    fotos_extra    = request.files.getlist('fotos_extra')

    if not foto_principal or not _extension_permitida(foto_principal.filename):
        return False, "La foto principal es obligatoria y debe ser JPG, PNG, WEBP o GIF."

    if not _tamano_permitido(foto_principal):
        return False, f"La foto principal supera el límite de {MAX_SIZE_MB} MB."

    if not _tipo_real_permitido(foto_principal):
        return False, "El archivo no es una imagen válida."

    id_producto = ProductoModel.insertar(
        nombre, precio, referencia, descripcion, categoria, estado
    )

    fn = _guardar_foto(foto_principal)
    ProductoModel.insertar_foto(id_producto, fn, es_principal=1, orden=0)

    for i, foto in enumerate(fotos_extra):
        if foto and foto.filename and _extension_permitida(foto.filename):
            if _tamano_permitido(foto) and _tipo_real_permitido(foto):
                fn = _guardar_foto(foto)
                ProductoModel.insertar_foto(id_producto, fn, es_principal=0, orden=i + 1)

    return True, "Producto subido correctamente."


def gestionar_edicion(request, id_producto):
    nombre      = request.form.get('nombre', '').strip()
    precio      = request.form.get('precio', '0')
    referencia  = request.form.get('referencia', '').strip()
    descripcion = request.form.get('descripcion', '').strip()
    categoria   = request.form.get('categoria', '').strip()
    estado      = request.form.get('estado', 'disponible')

    ProductoModel.editar(
        id_producto, nombre, precio, referencia, descripcion, categoria, estado
    )

    foto_principal = request.files.get('foto_principal')
    if foto_principal and foto_principal.filename and \
            _extension_permitida(foto_principal.filename):
        if not _tamano_permitido(foto_principal):
            return False, f"La foto supera el límite de {MAX_SIZE_MB} MB."
        if not _tipo_real_permitido(foto_principal):
            return False, "El archivo no es una imagen válida."
        fotos_actuales = ProductoModel.obtener_fotos(id_producto)
        for f in fotos_actuales:
            if f['es_principal']:
                ProductoModel.eliminar_foto(f['id_foto'])
        fn = _guardar_foto(foto_principal)
        ProductoModel.insertar_foto(id_producto, fn, es_principal=1, orden=0)

    fotos_extra    = request.files.getlist('fotos_extra')
    fotos_actuales = ProductoModel.obtener_fotos(id_producto)
    orden_base     = len(fotos_actuales)
    for i, foto in enumerate(fotos_extra):
        if foto and foto.filename and _extension_permitida(foto.filename):
            if _tamano_permitido(foto) and _tipo_real_permitido(foto):
                fn = _guardar_foto(foto)
                ProductoModel.insertar_foto(id_producto, fn, es_principal=0, orden=orden_base + i)

    return True, "Producto actualizado correctamente."