import os
from flask import (
    Flask, render_template, request, jsonify, session
)
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import timedelta

# ==========================================
#             CONFIGURACIÓN INICIAL
# ==========================================

# Flask busca automáticamente 'templates/' y 'static/'
app = Flask(__name__)

# --- Clave Secreta para Sesiones (¡OBLIGATORIO!) ---
# ¡IMPORTANTE! NUNCA la dejes aquí en producción.
# Usa variables de entorno (Render Environment Variables)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "###-TU_CLAVE_SECRETA_DE_PRUEBA-###")

# Configuración de sesión
app.permanent_session_lifetime = timedelta(minutes=30) # Sesión dura 30 minutos


# --- Conexión a MongoDB ---
# ¡IMPORTANTE! Usa una variable de entorno para la URL de conexión en Render
MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/yarboel_db") 
DB_NAME = os.environ.get("DB_NAME", "my_flask_db") # Reemplaza con el nombre de tu BD

try:
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    usuarios = db["usuarios"] # Asegúrate de que tu colección se llama "usuarios"
    print("Conexión a MongoDB exitosa.")
except Exception as e:
    print(f"Error al conectar a MongoDB: {e}")
    # En un entorno de producción, podrías querer manejar este error más agresivamente
    
# ==========================================
#              RUTAS HTML (GET)
# ==========================================

# Página principal
@app.route("/", methods=["GET"])
def home():
    # Pasa la información de la sesión a la plantilla para mostrarla (opcional)
    return render_template("index.html", user_session=session.get("user"))


# Página de inicio de sesión (HTML)
@app.route("/login", methods=["GET"])
def login_page():
    return render_template("login.html")


# Página de registro (HTML)
@app.route("/register", methods=["GET"])
def register_page():
    return render_template("register.html")


# Página de cerrar sesión
@app.route("/logout")
def logout():
    session.pop("user", None)
    return render_template("index.html", user_session=None) # Redirige al inicio sin sesión


# ==========================================
#                API LOGIN
# ==========================================

@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json()

    usuario = data.get("usuario")
    password = data.get("password")

    user = usuarios.find_one({"usuario": usuario})

    if not user:
        return jsonify({"ok": False, "msg": "Usuario no encontrado"}), 400

    if not check_password_hash(user["password"], password):
        return jsonify({"ok": False, "msg": "Contraseña incorrecta"}), 400

    # Guardar sesión
    session.permanent = True # Marca la sesión como permanente (por el timedelta)
    session["user"] = {
        "name": user["nombre"],
        "usuario": user["usuario"],
        "correo": user["correo"]
    }

    return jsonify({"ok": True, "msg": "Inicio de sesión exitoso"})


# ==========================================
#                API REGISTER
# ==========================================

@app.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json()

    nombre = data.get("nombre")
    usuario = data.get("usuario")
    correo = data.get("correo")
    password = data.get("password")

    # Validar campos básicos
    if not all([nombre, usuario, correo, password]):
        return jsonify({"ok": False, "msg": "Faltan campos obligatorios"}), 400

    # Validar usuario repetido
    if usuarios.find_one({"usuario": usuario}):
        return jsonify({"ok": False, "msg": "El usuario ya existe"}), 400

    # Encriptación
    hash_pass = generate_password_hash(password)

    usuarios.insert_one({
        "nombre": nombre,
        "usuario": usuario,
        "correo": correo,
        "password": hash_pass
    })

    return jsonify({"ok": True, "msg": "Usuario registrado correctamente"})


# ==========================================
#                EJECUTAR FLASK
# ==========================================

if __name__ == "__main__":
    app.run(debug=True) # Usar solo para desarrollo local