import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template
from flask_mysqldb import MySQL
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt
from werkzeug.security import check_password_hash

load_dotenv(override=True)

app = Flask(__name__)

# Conexión a la BD
app.config['MYSQL_HOST'] = os.environ['DB_HOST']
app.config['MYSQL_USER'] = os.environ['DB_USER']
app.config['MYSQL_PASSWORD'] = os.environ['DB_PASSWORD']
app.config['MYSQL_DB'] = os.environ['DB_NAME']
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'
app.config['JWT_SECRET_KEY'] = os.environ['JWT_SECRET']

mysql = MySQL(app)
jwt = JWTManager(app)

# ==========================================
# RUTAS DE ARCHIVOS ESTÁTICOS Y VISTAS HTML
# ==========================================
@app.route('/estilos/<path:filename>')
def servir_estilos(filename):
    return send_from_directory('estilos', filename)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/cosechas')
def vista_cosechas():
    return render_template('cosechas.html')

# ==========================================
# AUTENTICACIÓN (LOGIN JWT)
# ==========================================
@app.route('/api/login', methods=['POST'])
def login():
    datos = request.get_json()
    if not datos or not datos.get('email'):
        return jsonify({"error": "Email requerido"}), 400

    email = datos.get('email')

    cur = mysql.connection.cursor()
    cur.execute("SELECT id, nombre, apellido, email FROM usuarios WHERE email = %s", (email,))
    usuario = cur.fetchone()
    cur.close()

    if not usuario:
        return jsonify({"error": "Usuario no encontrado"}), 401

    token = create_access_token(identity=str(usuario['id']))
    return jsonify({"access_token": token, "usuario": usuario}), 200

# --- API CULTIVOS (CRUD COMPLETO) ---

@app.route('/api/cultivos', methods=['GET'])
def listar_cultivos():
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM cultivos ORDER BY id_cultivo")
    cultivos = cursor.fetchall()
    cursor.close()
    return jsonify(cultivos), 200


@app.route('/api/cultivos/<int:id_cultivo>', methods=['GET'])
def obtener_cultivo(id_cultivo):
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
    cultivo = cursor.fetchone()
    cursor.close()

    if cultivo is None:
        return jsonify({"error": "Cultivo no encontrado"}), 404
    return jsonify(cultivo), 200


@app.route('/api/cultivos', methods=['POST'])
@jwt_required()
def registrar_cultivo():
    rol = get_jwt().get('rol')
    if rol != 'admin':
        return jsonify({"error": "No tiene permiso para registrar cultivos"}), 403

    datos = request.get_json(silent=True) or {}
    nombre = datos.get('nombre')
    variedad = datos.get('variedad')
    dias_cosecha = datos.get('dias_cosecha', 60)
    descripcion = datos.get('descripcion')

    if not nombre or str(nombre).strip() == "":
        return jsonify({"error": "El nombre del cultivo es obligatorio"}), 400

    cursor = mysql.connection.cursor()
    cursor.execute(
        """
        INSERT INTO cultivos (nombre, variedad, dias_cosecha, descripcion)
        VALUES (%s, %s, %s, %s)
        """,
        (nombre.strip(), variedad, dias_cosecha, descripcion)
    )
    mysql.connection.commit()
    nuevo_id = cursor.lastrowid
    cursor.close()
    return jsonify({"mensaje": "Cultivo registrado", "id_cultivo": nuevo_id}), 201


@app.route('/api/cultivos/<int:id_cultivo>', methods=['PUT'])
def modificar_cultivo(id_cultivo):
    datos = request.get_json(silent=True) or {}
    nombre = datos.get('nombre')
    variedad = datos.get('variedad')
    dias_cosecha = datos.get('dias_cosecha', 60)
    descripcion = datos.get('descripcion')

    if not nombre or str(nombre).strip() == "":
        return jsonify({"error": "El nombre del cultivo es obligatorio"}), 400

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id_cultivo FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
    if cursor.fetchone() is None:
        cursor.close()
        return jsonify({"error": "Cultivo no encontrado"}), 404

    cursor.execute(
        """
        UPDATE cultivos
        SET nombre = %s, variedad = %s, dias_cosecha = %s, descripcion = %s
        WHERE id_cultivo = %s
        """,
        (nombre.strip(), variedad, dias_cosecha, descripcion, id_cultivo)
    )
    mysql.connection.commit()
    cursor.close()
    return jsonify({"mensaje": "Cultivo modificado", "id_cultivo": id_cultivo}), 200


@app.route('/api/cultivos/<int:id_cultivo>', methods=['PATCH'])
def actualizar_parcial_cultivo(id_cultivo):
    datos = request.get_json(silent=True) or {}
    campos_permitidos = ['nombre', 'variedad', 'dias_cosecha', 'descripcion']
    sets = []
    valores = []

    for campo in campos_permitidos:
        if campo in datos:
            valor = datos[campo]
            if campo == 'nombre' and (valor is None or str(valor).strip() == ""):
                return jsonify({"error": "El nombre del cultivo no puede estar vacío"}), 400
            if campo == 'nombre' and isinstance(valor, str):
                valor = valor.strip()
            sets.append(f"{campo} = %s")
            valores.append(valor)

    if not sets:
        return jsonify({"error": "No se enviaron campos válidos para actualizar"}), 400

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id_cultivo FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
    if cursor.fetchone() is None:
        cursor.close()
        return jsonify({"error": "Cultivo no encontrado"}), 404

    valores.append(id_cultivo)
    sql = f"UPDATE cultivos SET {', '.join(sets)} WHERE id_cultivo = %s"
    cursor.execute(sql, tuple(valores))
    mysql.connection.commit()
    cursor.close()
    return jsonify({"mensaje": "Cultivo actualizado parcialmente", "id_cultivo": id_cultivo}), 200


@app.route('/api/cultivos/<int:id_cultivo>', methods=['DELETE'])
def eliminar_cultivo(id_cultivo):
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT id_cultivo FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
    if cursor.fetchone() is None:
        cursor.close()
        return jsonify({"error": "Cultivo no encontrado"}), 404

    cursor.execute("SELECT COUNT(*) AS total FROM siembras WHERE id_cultivo = %s", (id_cultivo,))
    if cursor.fetchone()['total'] > 0:
        cursor.close()
        return jsonify({"error": "No se puede eliminar el cultivo porque tiene siembras registradas"}), 400

    cursor.execute("DELETE FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
    mysql.connection.commit()
    cursor.close()
    return jsonify({"mensaje": "Cultivo eliminado", "id_cultivo": id_cultivo}), 200
  