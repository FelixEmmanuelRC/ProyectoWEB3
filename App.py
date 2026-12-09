<<<<<<< Updated upstream
import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_mysqldb import MySQL
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from werkzeug.security import check_password_hash
import MySQLdb.cursors

load_dotenv()

app = Flask(__name__)

# Conexion a la BD
app.config['MYSQL_HOST'] = os.environ['DB_HOST']
app.config['MYSQL_USER']= os.environ['DB_USER']
app.config['MYSQL_PASSWORD'] = os.environ['DB_PASSWORD']
app.config['MYSQL_DB'] = os.environ['DB_NAME']
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'
app.config['JWT_SECRET_KEY'] = os.environ['JWT_SECRET']

mysql = MySQL(app)
jwt = JWTManager(app)

def get_cursor():
    return mysql.connection.cursor(MySQLdb.cursors.DictCursor)


@app.route("/estilos/<path:filename>")
def estilos(filename):
    return send_from_directory(os.path.join(app.root_path, "estilos"), filename)


@app.route("/huertos", methods=["GET"])
def vista_huertos():
    return render_template("huertos.html")

    
@app.route("/parcelas", methods=["GET"])
def vista_parcelas():
    return render_template("parcelas.html")


#Parte de Huertos======================

@app.route("/api/huertos", methods=["GET"])
def api_listar_huertos():
    cursor = get_cursor()
    try:
        cursor.execute("""
            SELECT id_huerto, nombre, ubicacion, superficie_total_m2, fecha_registro
            FROM huertos
            ORDER BY id_huerto ASC
        """)
        filas = cursor.fetchall()
        return jsonify(filas), 200
    except Exception as e:
        return jsonify({"ok": False, "error": "Error al listar huertos", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/huertos/<int:id_huerto>", methods=["GET"])
def api_obtener_huerto(id_huerto):
    cursor = get_cursor()
    try:
        cursor.execute("""
            SELECT id_huerto, nombre, ubicacion, superficie_total_m2, fecha_registro
            FROM huertos
            WHERE id_huerto = %s
        """, (id_huerto,))
        huerto = cursor.fetchone()
        if not huerto:
            return jsonify({"ok": False, "error": "Huerto no encontrado"}), 404
        return jsonify(huerto), 200
    except Exception as e:
        return jsonify({"ok": False, "error": "Error al obtener huerto", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/huertos", methods=["POST"])
@jwt_required()
def api_crear_huerto():
    data = request.get_json(silent=True) or {}
    nombre = (data.get("nombre") or "").strip()
    ubicacion = (data.get("ubicacion") or "").strip()
    superficie = data.get("superficie_total_m2")
    fecha_registro = data.get("fecha_registro")

    if not nombre or not ubicacion or superficie is None:
        return jsonify({"ok": False, "error": "Tiene que llenar todos los campos"}), 400

    try:
        superficie_val = float(superficie)
        if superficie_val <= 0:
            return jsonify({"ok": False, "error": "Error en la descripcion vuelva a introducir datos"}), 400
    except (ValueError, TypeError):
        return jsonify({"ok": False, "error": "Error en la descripcion vuelva a introducir datos"}), 400

    cursor = get_cursor()
    try:
        if fecha_registro:
            cursor.execute("""
                INSERT INTO huertos (nombre, ubicacion, superficie_total_m2, fecha_registro)
                VALUES (%s, %s, %s, %s)
            """, (nombre, ubicacion, superficie_val, fecha_registro))
        else:
            cursor.execute("""
                INSERT INTO huertos (nombre, ubicacion, superficie_total_m2)
                VALUES (%s, %s, %s)
            """, (nombre, ubicacion, superficie_val))

        mysql.connection.commit()
        nuevo_id = cursor.lastrowid

        cursor.execute("""
            SELECT id_huerto, nombre, ubicacion, superficie_total_m2, fecha_registro
            FROM huertos WHERE id_huerto = %s
        """, (nuevo_id,))
        creado = cursor.fetchone()
        return jsonify({"ok": True, "huerto": creado}), 201
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al crear huerto", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/huertos/<int:id_huerto>", methods=["PUT"])
@jwt_required()
def api_actualizar_huerto_put(id_huerto):
    data = request.get_json(silent=True) or {}
    nombre = (data.get("nombre") or "").strip()
    ubicacion = (data.get("ubicacion") or "").strip()
    superficie = data.get("superficie_total_m2")
    fecha_registro = data.get("fecha_registro")

    if not nombre or not ubicacion or superficie is None:
        return jsonify({"ok": False, "error": "Tiene que rellenar todos los espacios "}), 400

    try:
        superficie_val = float(superficie)
        if superficie_val <= 0:
            return jsonify({"ok": False, "error": "Error en la descripcion vuelva a introducir datos"}), 400
    except (ValueError, TypeError):
        return jsonify({"ok": False, "error": "Error en la descripcion vuelva a introducir datos"}), 400

    cursor = get_cursor()
    try:
        cursor.execute("SELECT id_huerto, fecha_registro FROM huertos WHERE id_huerto = %s", (id_huerto,))
        actual = cursor.fetchone()
        if not actual:
            return jsonify({"ok": False, "error": "Huerto no encontrado"}), 404

        fecha_final = fecha_registro if fecha_registro else actual["fecha_registro"]

        cursor.execute("""
            UPDATE huertos
            SET nombre = %s, ubicacion = %s, superficie_total_m2 = %s, fecha_registro = %s
            WHERE id_huerto = %s
        """, (nombre, ubicacion, superficie_val, fecha_final, id_huerto))
        mysql.connection.commit()

        cursor.execute("""
            SELECT id_huerto, nombre, ubicacion, superficie_total_m2, fecha_registro
            FROM huertos WHERE id_huerto = %s
        """, (id_huerto,))
        actualizado = cursor.fetchone()
        return jsonify({"ok": True, "huerto": actualizado}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al actualizar huerto", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/huertos/<int:id_huerto>", methods=["PATCH"])
# @jwt_required()
def api_actualizar_huerto_patch(id_huerto):
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({"ok": False, "error": "No se enviaron datos para actualizar"}), 400

    campos = []
    valores = []

    if "nombre" in data:
        nombre = (data["nombre"] or "").strip()
        if not nombre:
            return jsonify({"ok": False, "error": "nombre no puede estar vacío"}), 400
        campos.append("nombre = %s")
        valores.append(nombre)

    if "ubicacion" in data:
        ubicacion = (data["ubicacion"] or "").strip()
        if not ubicacion:
            return jsonify({"ok": False, "error": "ubicacion no puede estar vacía"}), 400
        campos.append("ubicacion = %s")
        valores.append(ubicacion)

    if "superficie_total_m2" in data:
        try:
            superficie_val = float(data["superficie_total_m2"])
            if superficie_val <= 0:
                return jsonify({"ok": False, "error": "Error en la descripcion vuelva a introducir datos"}), 400
        except (ValueError, TypeError):
            return jsonify({"ok": False, "error": "Error en la descripcion vuelva a introducir datos"}), 400
        campos.append("superficie_total_m2 = %s")
        valores.append(superficie_val)

    if not campos:
        return jsonify({"ok": False, "error": "Sin campos válidos para actualizar"}), 400

    valores.append(id_huerto)

    cursor = get_cursor()
    try:
        cursor.execute("SELECT id_huerto FROM huertos WHERE id_huerto = %s", (id_huerto,))
        if not cursor.fetchone():
            return jsonify({"ok": False, "error": "Huerto no encontrado"}), 404

        cursor.execute(f"UPDATE huertos SET {', '.join(campos)} WHERE id_huerto = %s", tuple(valores))
        mysql.connection.commit()

        cursor.execute("""
            SELECT id_huerto, nombre, ubicacion, superficie_total_m2, fecha_registro
            FROM huertos WHERE id_huerto = %s
        """, (id_huerto,))
        actualizado = cursor.fetchone()
        return jsonify({"ok": True, "huerto": actualizado}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al actualizar parcialmente", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/huertos/<int:id_huerto>", methods=["DELETE"])
# @jwt_required()
def api_eliminar_huerto(id_huerto):
    cursor = get_cursor()
    try:
        cursor.execute("SELECT id_huerto FROM huertos WHERE id_huerto = %s", (id_huerto,))
        if not cursor.fetchone():
            return jsonify({"ok": False, "error": "Huerto no encontrado"}), 404

        cursor.execute("DELETE FROM huertos WHERE id_huerto = %s", (id_huerto,))
        mysql.connection.commit()
        return jsonify({"ok": True, "mensaje": "Huerto eliminado", "id_huerto": id_huerto}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al eliminar huerto", "detalle": str(e)}), 500
    finally:
        cursor.close()


# ==========================================
# RUTAS API JSON PARA PARCELAS
# ==========================================

@app.route("/api/parcelas", methods=["GET"])
def api_listar_parcelas():
    id_huerto = request.args.get("id_huerto", type=int)
    disponible = request.args.get("disponible")

    query = """
        SELECT p.id_parcela, p.id_huerto, h.nombre AS nombre_huerto,
               p.codigo_parcela, p.area_m2, p.tipo_suelo, p.disponible
        FROM parcelas p
        JOIN huertos h ON p.id_huerto = h.id_huerto
        WHERE 1=1
    """
    params = []

    if id_huerto is not None:
        query += " AND p.id_huerto = %s"
        params.append(id_huerto)

    if disponible is not None:
        if disponible.lower() in ("true", "1", "si", "sí"):
            query += " AND p.disponible = TRUE"
        elif disponible.lower() in ("false", "0", "no"):
            query += " AND p.disponible = FALSE"

    query += " ORDER BY p.id_parcela ASC"

    cursor = get_cursor()
    try:
        cursor.execute(query, tuple(params))
        parcelas = cursor.fetchall()
        return jsonify(parcelas), 200
    except Exception as e:
        return jsonify({"ok": False, "error": "Error al listar parcelas", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/parcelas/<int:id_parcela>", methods=["GET"])
def api_obtener_parcela(id_parcela):
    cursor = get_cursor()
    try:
        cursor.execute("""
            SELECT p.id_parcela, p.id_huerto, h.nombre AS nombre_huerto,
                   p.codigo_parcela, p.area_m2, p.tipo_suelo, p.disponible
            FROM parcelas p
            JOIN huertos h ON p.id_huerto = h.id_huerto
            WHERE p.id_parcela = %s
        """, (id_parcela,))
        parcela = cursor.fetchone()
        if not parcela:
            return jsonify({"ok": False, "error": "Parcela no encontrada"}), 404
        return jsonify(parcela), 200
    except Exception as e:
        return jsonify({"ok": False, "error": "Error al obtener parcela", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/parcelas", methods=["POST"])
# @jwt_required()
def api_crear_parcela():
    data = request.get_json(silent=True) or {}
    id_huerto = data.get("id_huerto")
    codigo_parcela = (data.get("codigo_parcela") or "").strip()
    area_m2 = data.get("area_m2")
    tipo_suelo = (data.get("tipo_suelo") or "").strip() or None
    disponible = bool(data.get("disponible", True))

    if id_huerto is None or not codigo_parcela or area_m2 is None:
        return jsonify({"ok": False, "error": "Faltan campos obligatorios: id_huerto, codigo_parcela, area_m2"}), 400

    try:
        id_huerto_val = int(id_huerto)
        area_val = float(area_m2)
        if area_val <= 0:
            return jsonify({"ok": False, "error": "area_m2 debe ser mayor a 0"}), 400
    except (ValueError, TypeError):
        return jsonify({"ok": False, "error": "id_huerto debe ser entero y area_m2 numérico"}), 400

    cursor = get_cursor()
    try:
        cursor.execute("""
            INSERT INTO parcelas (id_huerto, codigo_parcela, area_m2, tipo_suelo, disponible)
            VALUES (%s, %s, %s, %s, %s)
        """, (id_huerto_val, codigo_parcela, area_val, tipo_suelo, disponible))
        mysql.connection.commit()
        nuevo_id = cursor.lastrowid

        cursor.execute("""
            SELECT p.id_parcela, p.id_huerto, h.nombre AS nombre_huerto,
                   p.codigo_parcela, p.area_m2, p.tipo_suelo, p.disponible
            FROM parcelas p
            JOIN huertos h ON p.id_huerto = h.id_huerto
            WHERE p.id_parcela = %s
        """, (nuevo_id,))
        creada = cursor.fetchone()
        return jsonify({"ok": True, "parcela": creada}), 201
    except MySQLdb.IntegrityError as e:
        mysql.connection.rollback()
        if e.args and e.args[0] == 1062:
            return jsonify({"ok": False, "error": "Ya existe una parcela con ese codigo_parcela"}), 409
        if e.args and e.args[0] == 1452:
            return jsonify({"ok": False, "error": "El id_huerto indicado no existe"}), 400
        return jsonify({"ok": False, "error": "Error de integridad en base de datos", "detalle": str(e)}), 400
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al crear parcela", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/parcelas/<int:id_parcela>", methods=["PUT"])
# @jwt_required()
def api_actualizar_parcela_put(id_parcela):
    data = request.get_json(silent=True) or {}
    id_huerto = data.get("id_huerto")
    codigo_parcela = (data.get("codigo_parcela") or "").strip()
    area_m2 = data.get("area_m2")
    tipo_suelo = (data.get("tipo_suelo") or "").strip() or None
    disponible = data.get("disponible")

    if id_huerto is None or not codigo_parcela or area_m2 is None or disponible is None:
        return jsonify({"ok": False, "error": "PUT requiere id_huerto, codigo_parcela, area_m2 y disponible"}), 400

    try:
        id_huerto_val = int(id_huerto)
        area_val = float(area_m2)
        if area_val <= 0:
            return jsonify({"ok": False, "error": "area_m2 debe ser mayor a 0"}), 400
    except (ValueError, TypeError):
        return jsonify({"ok": False, "error": "id_huerto debe ser entero y area_m2 numérico"}), 400

    disponible_val = bool(disponible) if not isinstance(disponible, str) else disponible.lower() in ("true", "1")

    cursor = get_cursor()
    try:
        cursor.execute("SELECT id_parcela FROM parcelas WHERE id_parcela = %s", (id_parcela,))
        if not cursor.fetchone():
            return jsonify({"ok": False, "error": "Parcela no encontrada"}), 404

        cursor.execute("""
            UPDATE parcelas
            SET id_huerto = %s, codigo_parcela = %s, area_m2 = %s, tipo_suelo = %s, disponible = %s
            WHERE id_parcela = %s
        """, (id_huerto_val, codigo_parcela, area_val, tipo_suelo, disponible_val, id_parcela))
        mysql.connection.commit()

        cursor.execute("""
            SELECT p.id_parcela, p.id_huerto, h.nombre AS nombre_huerto,
                   p.codigo_parcela, p.area_m2, p.tipo_suelo, p.disponible
            FROM parcelas p
            JOIN huertos h ON p.id_huerto = h.id_huerto
            WHERE p.id_parcela = %s
        """, (id_parcela,))
        actualizada = cursor.fetchone()
        return jsonify({"ok": True, "parcela": actualizada}), 200
    except MySQLdb.IntegrityError as e:
        mysql.connection.rollback()
        if e.args and e.args[0] == 1062:
            return jsonify({"ok": False, "error": "Ya existe otra parcela con ese codigo_parcela"}), 409
        if e.args and e.args[0] == 1452:
            return jsonify({"ok": False, "error": "El id_huerto indicado no existe"}), 400
        return jsonify({"ok": False, "error": "Error de integridad en base de datos", "detalle": str(e)}), 400
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al actualizar parcela", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/parcelas/<int:id_parcela>", methods=["PATCH"])
# @jwt_required()
def api_actualizar_parcela_patch(id_parcela):
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({"ok": False, "error": "No se enviaron campos para actualizar"}), 400

    campos = []
    valores = []

    if "id_huerto" in data:
        try:
            campos.append("id_huerto = %s")
            valores.append(int(data["id_huerto"]))
        except (ValueError, TypeError):
            return jsonify({"ok": False, "error": "id_huerto debe ser un entero válido"}), 400

    if "codigo_parcela" in data:
        codigo = (data["codigo_parcela"] or "").strip()
        if not codigo:
            return jsonify({"ok": False, "error": "codigo_parcela no puede estar vacío"}), 400
        campos.append("codigo_parcela = %s")
        valores.append(codigo)

    if "area_m2" in data:
        try:
            area_val = float(data["area_m2"])
            if area_val <= 0:
                return jsonify({"ok": False, "error": "area_m2 debe ser mayor a 0"}), 400
        except (ValueError, TypeError):
            return jsonify({"ok": False, "error": "area_m2 debe ser un número válido"}), 400
        campos.append("area_m2 = %s")
        valores.append(area_val)

    if "tipo_suelo" in data:
        suelo = (data["tipo_suelo"] or "").strip()
        campos.append("tipo_suelo = %s")
        valores.append(suelo if suelo else None)

    if "disponible" in data:
        disp = data["disponible"]
        disp_val = bool(disp) if not isinstance(disp, str) else disp.lower() in ("true", "1")
        campos.append("disponible = %s")
        valores.append(disp_val)

    if not campos:
        return jsonify({"ok": False, "error": "Ningún campo válido para actualizar"}), 400

    valores.append(id_parcela)

    cursor = get_cursor()
    try:
        cursor.execute("SELECT id_parcela FROM parcelas WHERE id_parcela = %s", (id_parcela,))
        if not cursor.fetchone():
            return jsonify({"ok": False, "error": "Parcela no encontrada"}), 404

        cursor.execute(f"UPDATE parcelas SET {', '.join(campos)} WHERE id_parcela = %s", tuple(valores))
        mysql.connection.commit()

        cursor.execute("""
            SELECT p.id_parcela, p.id_huerto, h.nombre AS nombre_huerto,
                   p.codigo_parcela, p.area_m2, p.tipo_suelo, p.disponible
            FROM parcelas p
            JOIN huertos h ON p.id_huerto = h.id_huerto
            WHERE p.id_parcela = %s
        """, (id_parcela,))
        actualizada = cursor.fetchone()
        return jsonify({"ok": True, "parcela": actualizada}), 200
    except MySQLdb.IntegrityError as e:
        mysql.connection.rollback()
        if e.args and e.args[0] == 1062:
            return jsonify({"ok": False, "error": "Ya existe otra parcela con ese codigo_parcela"}), 409
        if e.args and e.args[0] == 1452:
            return jsonify({"ok": False, "error": "El id_huerto indicado no existe"}), 400
        return jsonify({"ok": False, "error": "Error de integridad en base de datos", "detalle": str(e)}), 400
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al actualizar parcialmente la parcela", "detalle": str(e)}), 500
    finally:
        cursor.close()


@app.route("/api/parcelas/<int:id_parcela>", methods=["DELETE"])
# @jwt_required()
def api_eliminar_parcela(id_parcela):
    cursor = get_cursor()
    try:
        cursor.execute("SELECT id_parcela FROM parcelas WHERE id_parcela = %s", (id_parcela,))
        if not cursor.fetchone():
            return jsonify({"ok": False, "error": "Parcela no encontrada"}), 404

        cursor.execute("DELETE FROM parcelas WHERE id_parcela = %s", (id_parcela,))
        mysql.connection.commit()
        return jsonify({"ok": True, "mensaje": "Parcela eliminada", "id_parcela": id_parcela}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al eliminar parcela", "detalle": str(e)}), 500
    finally:
        cursor.close()


if __name__ == "__main__":
    app.run(debug=True)
=======
import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template
from flask_mysqldb import MySQL

load_dotenv(override=True)

app = Flask(__name__)

# Conexion a la BD (Ahora apuntando a gestion_huertos)
app.config['MYSQL_HOST'] = os.environ['DB_HOST']
app.config['MYSQL_USER'] = os.environ['DB_USER']
app.config['MYSQL_PASSWORD'] = os.environ['DB_PASSWORD']
app.config['MYSQL_DB'] = os.environ['DB_NAME']
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)

@app.route('/')
def inicio():
    return jsonify({"mensaje": "API Sistema de Gestión de Huertos funcionando correctamente"})

# --- RUTAS DE EJEMPLO PARA TU PROYECTO ---

# 1. Obtener todos los huertos
@app.route('/api/huertos', methods=['GET'])
def get_huertos():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM huertos")
    huertos = cur.fetchall()
    cur.close()
    return jsonify(huertos)

# 2. Obtener todas las parcelas de un huerto específico (ej: /api/huertos/1/parcelas)
@app.route('/api/huertos/<int:id_huerto>/parcelas', methods=['GET'])
def get_parcelas_por_huerto(id_huerto):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM parcelas WHERE id_huerto = %s", (id_huerto,))
    parcelas = cur.fetchall()
    cur.close()
    if not parcelas:
        return jsonify({"mensaje": "No se encontraron parcelas para este huerto"}), 404
    return jsonify(parcelas)

# 3. Obtener todos los usuarios
@app.route('/api/usuarios', methods=['GET'])
def get_usuarios():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, nombre, apellido, email, telefono FROM usuarios")
    usuarios = cur.fetchall()
    cur.close()
    return jsonify(usuarios)

# 4. Obtener el historial de cosechas (usando la consulta JOIN que ya tienes en tu SQL)
@app.route('/api/cosechas/historial', methods=['GET'])
def get_historial_cosechas():
    cur = mysql.connection.cursor()
    query = """
        SELECT
            p.codigo_parcela AS parcela,
            h.nombre AS huerto,
            c.nombre AS cultivo,
            s.fecha_siembra,
            co.fecha_cosecha,
            co.cantidad_cosechada,
            co.unidad
        FROM cosechas co
        JOIN siembras s ON co.id_siembra = s.id_siembra
        JOIN parcelas p ON s.id_parcela = p.id_parcela
        JOIN huertos h ON p.id_huerto = h.id_huerto
        JOIN cultivos c ON s.id_cultivo = c.id_cultivo
        ORDER BY co.fecha_cosecha DESC
    """
    cur.execute(query)
    historial = cur.fetchall()
    cur.close()
    return jsonify(historial)


# RUTAS PARA LA TABLA SIEMBRAS


# 1. GET: Obtener todas las siembras (con datos de parcela y cultivo para que se vea mejor)
@app.route('/api/siembras', methods=['GET'])
def get_siembras():
    cur = mysql.connection.cursor()
    # Hacemos un JOIN para traer nombres en lugar de solo IDs
    query = """
        SELECT s.id_siembra, s.id_parcela, p.codigo_parcela AS parcela_nombre, 
               s.id_cultivo, c.nombre AS cultivo_nombre, 
               s.id_usuario, u.nombre AS usuario_nombre,
               s.fecha_siembra, s.fecha_estimada_cosecha, s.estado, s.observaciones
        FROM siembras s
        LEFT JOIN parcelas p ON s.id_parcela = p.id_parcela
        LEFT JOIN cultivos c ON s.id_cultivo = c.id_cultivo
        LEFT JOIN usuarios u ON s.id_usuario = u.id
    """
    cur.execute(query)
    siembras = cur.fetchall()
    cur.close()
    return jsonify(siembras)

# 2. POST: Crear una nueva siembra
@app.route('/api/siembras', methods=['POST'])
def create_siembra():
    data = request.get_json()
    
    # Extraemos los datos que vienen del formulario
    id_parcela = data.get('id_parcela')
    id_cultivo = data.get('id_cultivo')
    id_usuario = data.get('id_usuario') # Puede ser nulo
    fecha_siembra = data.get('fecha_siembra')
    fecha_estimada = data.get('fecha_estimada_cosecha')
    estado = data.get('estado', 'activa')
    observaciones = data.get('observaciones', '')

    if not id_parcela or not id_cultivo or not fecha_siembra:
        return jsonify({"error": "Faltan datos obligatorios (parcela, cultivo, fecha)"}), 400

    cur = mysql.connection.cursor()
    query = """
        INSERT INTO siembras (id_parcela, id_cultivo, id_usuario, fecha_siembra, fecha_estimada_cosecha, estado, observaciones) 
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    cur.execute(query, (id_parcela, id_cultivo, id_usuario, fecha_siembra, fecha_estimada, estado, observaciones))
    mysql.connection.commit() # IMPORTANTE: Guardar cambios en la BD
    cur.close()
    
    return jsonify({"mensaje": "Siembra creada exitosamente"}), 201

# 3. PUT: Actualizar una siembra existente (cambiar estado, observaciones o fechas)
@app.route('/api/siembras/<int:id_siembra>', methods=['PUT'])
def update_siembra(id_siembra):
    data = request.get_json()
    
    # Asumimos que se envían los datos a actualizar
    estado = data.get('estado')
    observaciones = data.get('observaciones')
    fecha_estimada = data.get('fecha_estimada_cosecha')

    cur = mysql.connection.cursor()
    query = """
        UPDATE siembras 
        SET estado = %s, observaciones = %s, fecha_estimada_cosecha = %s 
        WHERE id_siembra = %s
    """
    cur.execute(query, (estado, observaciones, fecha_estimada, id_siembra))
    mysql.connection.commit()
    cur.close()
    
    return jsonify({"mensaje": f"Siembra {id_siembra} actualizada correctamente"})

# 4. DELETE: Eliminar una siembra
@app.route('/api/siembras/<int:id_siembra>', methods=['DELETE'])
def delete_siembra(id_siembra):
    cur = mysql.connection.cursor()
    query = "DELETE FROM siembras WHERE id_siembra = %s"
    cur.execute(query, (id_siembra,))
    mysql.connection.commit()
    cur.close()
    
    return jsonify({"mensaje": f"Siembra {id_siembra} eliminada correctamente"})

@app.route('/siembras')
def vista_siembras():
    return render_template('siembras.html')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
>>>>>>> Stashed changes
