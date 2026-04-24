import os
import logging
from functools import wraps
from datetime import date

from dotenv import load_dotenv
load_dotenv()

from flask import (Flask, render_template, request,
                   redirect, url_for, session, flash)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from flask_talisman import Talisman

from models.producto_model import ProductoModel
from models.usuario_model  import UsuarioModel
from models.config_model   import ConfigModel
from controllers.producto_controller import gestionar_subida, gestionar_edicion

# ── App ──────────────────────────────────────────────────────
app = Flask(__name__,
            template_folder='views/templates',
            static_folder='static')

app.secret_key = os.getenv('SECRET_KEY', 'clave_fallback_solo_desarrollo')

# ── CSRF ─────────────────────────────────────────────────────
csrf = CSRFProtect(app)

# ── Rate Limiting ─────────────────────────────────────────────
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://"
)

# ── Talisman — Headers de seguridad ──────────────────────────
Talisman(
    app,
    force_https=False,
    content_security_policy=False,
    x_xss_protection=True,
    x_content_type_options=True,
    frame_options='DENY'
)

# ── Logs de intentos fallidos ─────────────────────────────────
logging.basicConfig(
    filename='seguridad.log',
    level=logging.WARNING,
    format='%(asctime)s %(levelname)s %(message)s'
)

# ── Protección de rutas ───────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin'):
            flash('Debes iniciar sesión para acceder.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ── Errores personalizados ────────────────────────────────────
@app.errorhandler(404)
def pagina_no_encontrada(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def error_interno(e):
    return render_template('500.html'), 500

@app.errorhandler(429)
def demasiados_intentos(e):
    return render_template('login.html',
                           error_rate='Demasiados intentos. Espera unos minutos.'), 429


# ── Catálogo público ──────────────────────────────────────────
@app.route('/')
def catalogo():
    busqueda   = request.args.get('q', '').strip()
    categoria  = request.args.get('categoria', '').strip()
    productos  = ProductoModel.buscar(busqueda, categoria)
    config     = ConfigModel.obtener()
    categorias = ProductoModel.obtener_categorias()
    ids        = [p['id_producto'] for p in productos]
    fotos_dict = ProductoModel.obtener_fotos_bulk(ids)
    for p in productos:
        fotos = fotos_dict.get(p['id_producto'], [])
        if not fotos and p.get('foto_principal'):
            fotos = [p['foto_principal']]
        p['fotos'] = fotos
    return render_template('index.html',
                           productos=productos, config=config,
                           categorias=categorias,
                           busqueda=busqueda, categoria_activa=categoria)


# ── Auth ──────────────────────────────────────────────────────
@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def login():
    if session.get('admin'):
        return redirect(url_for('admin_panel'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user     = UsuarioModel.buscar_por_username(username)

        if user and user['rol'] == 'admin' and \
                UsuarioModel.verificar_password(user, password):
            session['admin']    = True
            session['username'] = user['username']
            flash('Bienvenido, ' + user['username'], 'success')
            return redirect(url_for('admin_panel'))

        logging.warning(f"Login fallido — usuario: '{username}' IP: {request.remote_addr}")
        flash('Usuario o contraseña incorrectos.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Sesión cerrada.', 'info')
    return redirect(url_for('catalogo'))


# ── Panel Admin ───────────────────────────────────────────────
@app.route('/gestion-interna')
@login_required
def admin_panel():
    productos = ProductoModel.obtener_todos()
    config    = ConfigModel.obtener()
    return render_template('admin.html', productos=productos, config=config)


@app.route('/gestion-interna/subir', methods=['POST'])
@login_required
def subir():
    ok, msg = gestionar_subida(request)
    flash(msg, 'success' if ok else 'danger')
    return redirect(url_for('admin_panel'))


@app.route('/gestion-interna/editar/<int:id>', methods=['GET', 'POST'])
@login_required
def editar(id):
    producto = ProductoModel.obtener_por_id(id)
    if not producto:
        flash('Producto no encontrado.', 'danger')
        return redirect(url_for('admin_panel'))
    if request.method == 'POST':
        ok, msg = gestionar_edicion(request, id)
        flash(msg, 'success' if ok else 'danger')
        return redirect(url_for('admin_panel'))
    fotos = ProductoModel.obtener_fotos(id)
    return render_template('editar.html', producto=producto, fotos=fotos)


@app.route('/gestion-interna/foto/eliminar/<int:id_foto>')
@login_required
def eliminar_foto(id_foto):
    ProductoModel.eliminar_foto(id_foto)
    flash('Foto eliminada.', 'success')
    return redirect(request.referrer or url_for('admin_panel'))


@app.route('/gestion-interna/estado/<int:id>/<string:estado>')
@login_required
def cambiar_estado(id, estado):
    if estado not in ('disponible', 'vendido'):
        flash('Estado no válido.', 'danger')
        return redirect(url_for('admin_panel'))
    ok = ProductoModel.cambiar_estado(id, estado)
    if ok:
        flash(f'Producto marcado como {estado}.', 'success')
    else:
        flash('⛔ Una prenda vendida no puede volver a estar disponible.', 'danger')
    return redirect(url_for('admin_panel'))


@app.route('/gestion-interna/eliminar/<int:id>')
@login_required
def eliminar(id):
    ok, msg = ProductoModel.eliminar(id)
    flash(msg, 'success' if ok else 'danger')
    return redirect(url_for('admin_panel'))


@app.route('/gestion-interna/config', methods=['POST'])
@login_required
def guardar_config():
    ConfigModel.actualizar(
        request.form.get('nombre_tienda', ''),
        request.form.get('whatsapp', ''),
        request.form.get('mensaje_whatsapp', ''),
        request.form.get('instagram', ''),
        request.form.get('facebook', '')
    )
    flash('Configuración guardada.', 'success')
    return redirect(url_for('admin_panel'))


@app.route('/gestion-interna/historial')
@login_required
def historial():
    ventas     = ProductoModel.obtener_historial()
    config     = ConfigModel.obtener()
    hoy        = date.today()
    ventas_hoy = [v for v in ventas if v['fecha_venta'].date() == hoy]
    total_hoy  = sum(float(v['precio_vendido']) for v in ventas_hoy)
    return render_template('historial.html',
                           ventas=ventas, config=config,
                           ventas_hoy=ventas_hoy, total_hoy=total_hoy)


if __name__ == '__main__':
    app.run(debug=False)