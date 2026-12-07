import os
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_mysqldb import MySQL
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Configuración de MySQL
app.config['MYSQL_HOST'] = os.getenv('DB_HOST', 'localhost')
app.config['MYSQL_USER'] = os.getenv('DB_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.getenv('DB_PASSWORD', '')
app.config['MYSQL_DB'] = os.getenv('DB_NAME', 'gestion_huertos')
app.config['MYSQL_PORT'] = int(os.getenv('DB_PORT', 3306))
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

# Configuración de JWT
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET', 'mi_clave_secreta')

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

# ==========================================
# MÓDULO 3: COSECHAS E HISTORIAL (API REST)
# ==========================================

# 1. GET: Listar todas las cosechas con detalle de huerto, parcela y cultivo
@app.route('/api/cosechas', methods=['GET'])
def obtener_cosechas():
    cur = mysql.connection.cursor()
    query = """
        SELECT co.id_cosecha, co.id_siembra, co.fecha_cosecha, co.cantidad_cosechada,
               co.unidad, co.observaciones, p.codigo_parcela, h.nombre AS huerto,
               c.nombre AS cultivo
        FROM cosechas co
        JOIN siembras s ON co.id_siembra = s.id_siembra
        JOIN parcelas p ON s.id_parcela = p.id_parcela
        JOIN huertos h ON p.id_huerto = h.id_huerto
        JOIN cultivos c ON s.id_cultivo = c.id_cultivo
        ORDER BY co.fecha_cosecha DESC
    """
    cur.execute(query)
    cosechas = cur.fetchall()
    cur.close()
    return jsonify(cosechas), 200

# 2. POST: Registrar una nueva cosecha (Protegido con JWT)
@app.route('/api/cosechas', methods=['POST'])
@jwt_required()
def registrar_cosecha():
    datos = request.get_json()
    id_siembra = datos.get('id_siembra')
    fecha_cosecha = datos.get('fecha_cosecha')
    cantidad_cosechada = datos.get('cantidad_cosechada')
    unidad = datos.get('unidad', 'kg')
    observaciones = datos.get('observaciones', '')
    finalizar_siembra = datos.get('finalizar_siembra', False)

    if not all([id_siembra, fecha_cosecha, cantidad_cosechada]):
        return jsonify({"error": "id_siembra, fecha_cosecha y cantidad_cosechada son obligatorios"}), 400

    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            INSERT INTO cosechas (id_siembra, fecha_cosecha, cantidad_cosechada, unidad, observaciones)
            VALUES (%s, %s, %s, %s, %s)
        """, (id_siembra, fecha_cosecha, cantidad_cosechada, unidad, observaciones))

        if finalizar_siembra:
            cur.execute("UPDATE siembras SET estado = 'cosechado' WHERE id_siembra = %s", (id_siembra,))

        mysql.connection.commit()
        nuevo_id = cur.lastrowid
        return jsonify({"mensaje": "Cosecha registrada correctamente", "id_cosecha": nuevo_id}), 201
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()

# 3. PUT: Actualizar una cosecha existente (Protegido con JWT)
@app.route('/api/cosechas/<int:id_cosecha>', methods=['PUT'])
@jwt_required()
def actualizar_cosecha(id_cosecha):
    datos = request.get_json()
    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            UPDATE cosechas
            SET fecha_cosecha = %s, cantidad_cosechada = %s, unidad = %s, observaciones = %s
            WHERE id_cosecha = %s
        """, (
            datos.get('fecha_cosecha'),
            datos.get('cantidad_cosechada'),
            datos.get('unidad', 'kg'),
            datos.get('observaciones', ''),
            id_cosecha
        ))
        mysql.connection.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Cosecha no encontrada"}), 404
        return jsonify({"mensaje": "Cosecha actualizada correctamente"}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()

# 4. DELETE: Eliminar una cosecha (Protegido con JWT)
@app.route('/api/cosechas/<int:id_cosecha>', methods=['DELETE'])
@jwt_required()
def eliminar_cosecha(id_cosecha):
    cur = mysql.connection.cursor()
    try:
        cur.execute("DELETE FROM cosechas WHERE id_cosecha = %s", (id_cosecha,))
        mysql.connection.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Cosecha no encontrada"}), 404
        return jsonify({"mensaje": "Cosecha eliminada correctamente"}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()

# 5. GET: Consultar historial de cosechas por parcela
@app.route('/api/cosechas/parcela/<int:id_parcela>', methods=['GET'])
def historial_por_parcela(id_parcela):
    cur = mysql.connection.cursor()
    query = """
        SELECT p.id_parcela, p.codigo_parcela AS parcela, h.nombre AS huerto,
               c.nombre AS cultivo, s.fecha_siembra, s.estado AS estado_siembra,
               co.id_cosecha, co.fecha_cosecha, co.cantidad_cosechada, co.unidad, co.observaciones
        FROM cosechas co
        JOIN siembras s ON co.id_siembra = s.id_siembra
        JOIN parcelas p ON s.id_parcela = p.id_parcela
        JOIN huertos h ON p.id_huerto = h.id_huerto
        JOIN cultivos c ON s.id_cultivo = c.id_cultivo
        WHERE p.id_parcela = %s
        ORDER BY co.fecha_cosecha DESC
    """
    cur.execute(query, (id_parcela,))
    historial = cur.fetchall()
    cur.close()
    return jsonify(historial), 200

# 6. GET: Reporte de producción agrícola por cultivo y periodo
@app.route('/api/reportes/produccion', methods=['GET'])
def reporte_produccion():
    fecha_inicio = request.args.get('fecha_inicio')
    fecha_fin = request.args.get('fecha_fin')
    id_cultivo = request.args.get('id_cultivo')

    cur = mysql.connection.cursor()
    query = """
        SELECT c.id_cultivo, c.nombre AS cultivo, c.variedad,
               COUNT(co.id_cosecha) AS total_cosechas,
               SUM(co.cantidad_cosechada) AS produccion_total,
               co.unidad
        FROM cosechas co
        JOIN siembras s ON co.id_siembra = s.id_siembra
        JOIN cultivos c ON s.id_cultivo = c.id_cultivo
        WHERE 1=1
    """
    params = []

    if fecha_inicio and fecha_fin:
        query += " AND co.fecha_cosecha BETWEEN %s AND %s"
        params.extend([fecha_inicio, fecha_fin])
    if id_cultivo:
        query += " AND c.id_cultivo = %s"
        params.append(id_cultivo)

    query += " GROUP BY c.id_cultivo, c.nombre, c.variedad, co.unidad ORDER BY produccion_total DESC"

    cur.execute(query, tuple(params))
    reporte = cur.fetchall()
    cur.close()
    return jsonify(reporte), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)