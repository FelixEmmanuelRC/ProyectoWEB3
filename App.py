import os
from dotenv import load_dotenv
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_mysqldb import MySQL
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity, get_jwt
from werkzeug.security import check_password_hash
import MySQLdb.cursors

load_dotenv(override=True)

app = Flask(__name__)

# Configuración de MySQL (unificada con valores por defecto)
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


def get_cursor():
    return mysql.connection.cursor(MySQLdb.cursors.DictCursor)


# ==========================================
# RUTAS DE ARCHIVOS ESTÁTICOS Y VISTAS HTML
# ==========================================

@app.route('/estilos/<path:filename>')
def servir_estilos(filename):
    return send_from_directory(os.path.join(app.root_path, 'estilos'), filename)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/huertos', methods=['GET'])
def vista_huertos():
    return render_template('huertos.html')


@app.route('/cultivos', methods=['GET'])
def vista_cultivos():
    return render_template('cultivos.html')


@app.route('/parcelas', methods=['GET'])
def vista_parcelas():
    return render_template('parcelas.html')


@app.route('/siembras', methods=['GET'])
def vista_siembras():
    return render_template('siembras.html')


@app.route('/cosechas', methods=['GET'])
def vista_cosechas():
    return render_template('cosechas.html')

@app.route('/usuarios', methods=['GET'])
def vista_usuarios():
    return render_template('usuarios.html')


# ==========================================
# AUTENTICACIÓN (LOGIN JWT) Y USUARIOS
# ==========================================

@app.route('/api/login', methods=['POST'])
def login():
    datos = request.get_json(silent=True) or {}
    if not datos.get('email'):
        return jsonify({"error": "Email requerido"}), 400

    email = datos.get('email')

    cur = get_cursor()
    try:
        cur.execute("SELECT id, nombre, apellido, email FROM usuarios WHERE email = %s", (email,))
        usuario = cur.fetchone()
    finally:
        cur.close()

    if not usuario:
        return jsonify({"error": "Usuario no encontrado"}), 401

    token = create_access_token(identity=str(usuario['id']))
    return jsonify({"access_token": token, "usuario": usuario}), 200


@app.route('/api/usuarios', methods=['GET'])
def get_usuarios():
    cur = get_cursor()
    try:
        cur.execute("SELECT id, nombre, apellido, email, telefono FROM usuarios")
        usuarios = cur.fetchall()
        return jsonify(usuarios), 200
    except Exception as e:
        return jsonify({"ok": False, "error": "Error al listar usuarios", "detalle": str(e)}), 500
    finally:
        cur.close()


# ==========================================
# MÓDULO CULTIVOS (CRUD COMPLETO)
# ==========================================

@app.route('/api/cultivos', methods=['GET'])
def listar_cultivos():
    cursor = get_cursor()
    try:
        cursor.execute("SELECT * FROM cultivos ORDER BY id_cultivo")
        cultivos = cursor.fetchall()
        return jsonify(cultivos), 200
    finally:
        cursor.close()


@app.route('/api/cultivos/<int:id_cultivo>', methods=['GET'])
def obtener_cultivo(id_cultivo):
    cursor = get_cursor()
    try:
        cursor.execute("SELECT * FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
        cultivo = cursor.fetchone()
        if cultivo is None:
            return jsonify({"error": "Cultivo no encontrado"}), 404
        return jsonify(cultivo), 200
    finally:
        cursor.close()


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

    cursor = get_cursor()
    try:
        cursor.execute(
            """
            INSERT INTO cultivos (nombre, variedad, dias_cosecha, descripcion)
            VALUES (%s, %s, %s, %s)
            """,
            (nombre.strip(), variedad, dias_cosecha, descripcion)
        )
        mysql.connection.commit()
        nuevo_id = cursor.lastrowid
        return jsonify({"mensaje": "Cultivo registrado", "id_cultivo": nuevo_id}), 201
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@app.route('/api/cultivos/<int:id_cultivo>', methods=['PUT'])
def modificar_cultivo(id_cultivo):
    datos = request.get_json(silent=True) or {}
    nombre = datos.get('nombre')
    variedad = datos.get('variedad')
    dias_cosecha = datos.get('dias_cosecha', 60)
    descripcion = datos.get('descripcion')

    if not nombre or str(nombre).strip() == "":
        return jsonify({"error": "El nombre del cultivo es obligatorio"}), 400

    cursor = get_cursor()
    try:
        cursor.execute("SELECT id_cultivo FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
        if cursor.fetchone() is None:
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
        return jsonify({"mensaje": "Cultivo modificado", "id_cultivo": id_cultivo}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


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

    cursor = get_cursor()
    try:
        cursor.execute("SELECT id_cultivo FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
        if cursor.fetchone() is None:
            return jsonify({"error": "Cultivo no encontrado"}), 404

        valores.append(id_cultivo)
        sql = f"UPDATE cultivos SET {', '.join(sets)} WHERE id_cultivo = %s"
        cursor.execute(sql, tuple(valores))
        mysql.connection.commit()
        return jsonify({"mensaje": "Cultivo actualizado parcialmente", "id_cultivo": id_cultivo}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


@app.route('/api/cultivos/<int:id_cultivo>', methods=['DELETE'])
def eliminar_cultivo(id_cultivo):
    cursor = get_cursor()
    try:
        cursor.execute("SELECT id_cultivo FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
        if cursor.fetchone() is None:
            return jsonify({"error": "Cultivo no encontrado"}), 404

        cursor.execute("SELECT COUNT(*) AS total FROM siembras WHERE id_cultivo = %s", (id_cultivo,))
        if cursor.fetchone()['total'] > 0:
            return jsonify({"error": "No se puede eliminar el cultivo porque tiene siembras registradas"}), 400

        cursor.execute("DELETE FROM cultivos WHERE id_cultivo = %s", (id_cultivo,))
        mysql.connection.commit()
        return jsonify({"mensaje": "Cultivo eliminado", "id_cultivo": id_cultivo}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()


# ==========================================
# MÓDULO HUERTOS
# ==========================================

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
        return jsonify({"ok": False, "error": "Tiene que rellenar todos los espacios"}), 400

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


@app.route('/api/huertos/<int:id_huerto>/parcelas', methods=['GET'])
def get_parcelas_por_huerto(id_huerto):
    cur = get_cursor()
    try:
        cur.execute("SELECT * FROM parcelas WHERE id_huerto = %s", (id_huerto,))
        parcelas = cur.fetchall()
        if not parcelas:
            return jsonify({"mensaje": "No se encontraron parcelas para este huerto"}), 404
        return jsonify(parcelas), 200
    finally:
        cur.close()


# ==========================================
# MÓDULO PARCELAS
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


# ==========================================
# MÓDULO SIEMBRAS
# ==========================================

@app.route('/api/siembras', methods=['GET'])
def get_siembras():
    cur = get_cursor()
    try:
        query = """
            SELECT s.id_siembra, s.id_parcela, p.codigo_parcela AS parcela_nombre,
                   s.id_cultivo, c.nombre AS cultivo_nombre,
                   s.id_usuario, u.nombre AS usuario_nombre,
                   DATE_FORMAT(s.fecha_siembra, '%d/%m/%Y') AS fecha_siembra, 
                   DATE_FORMAT(s.fecha_estimada_cosecha, '%d/%m/%Y') AS fecha_estimada_cosecha, 
                   s.estado, s.observaciones
            FROM siembras s
            LEFT JOIN parcelas p ON s.id_parcela = p.id_parcela
            LEFT JOIN cultivos c ON s.id_cultivo = c.id_cultivo
            LEFT JOIN usuarios u ON s.id_usuario = u.id
        """
        cur.execute(query)
        siembras = cur.fetchall()
        return jsonify(siembras), 200
    finally:
        cur.close()


@app.route('/api/siembras', methods=['POST'])
def create_siembra():
    data = request.get_json(silent=True) or {}

    id_parcela = data.get('id_parcela')
    id_cultivo = data.get('id_cultivo')
    id_usuario = data.get('id_usuario')
    fecha_siembra = data.get('fecha_siembra')
    fecha_estimada = data.get('fecha_estimada_cosecha')
    estado = data.get('estado', 'sembrado')
    observaciones = data.get('observaciones', '')

    if not id_parcela or not id_cultivo or not fecha_siembra:
        return jsonify({"error": "Faltan datos obligatorios (parcela, cultivo, fecha)"}), 400

    cur = get_cursor()
    try:
        query = """
            INSERT INTO siembras (id_parcela, id_cultivo, id_usuario, fecha_siembra, fecha_estimada_cosecha, estado, observaciones)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cur.execute(query, (id_parcela, id_cultivo, id_usuario, fecha_siembra, fecha_estimada, estado, observaciones))
        mysql.connection.commit()
        return jsonify({"mensaje": "Siembra creada exitosamente"}), 201
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()


@app.route('/api/siembras/<int:id_siembra>', methods=['PUT'])
def update_siembra(id_siembra):
    data = request.get_json(silent=True) or {}

    id_parcela = data.get('id_parcela')
    id_cultivo = data.get('id_cultivo')
    id_usuario = data.get('id_usuario')
    fecha_siembra = data.get('fecha_siembra')
    fecha_estimada = data.get('fecha_estimada_cosecha')
    estado = data.get('estado')
    observaciones = data.get('observaciones')

    # Si el JS envía la fecha vacía por error, no rebotamos la petición, 
    # simplemente no actualizamos esa columna (o le ponemos NULL si es la estimada).
    if fecha_estimada == "": fecha_estimada = None
    
    if fecha_siembra and '/' in fecha_siembra:
        partes = fecha_siembra.split('/')
        fecha_siembra = f"{partes[2]}-{partes[1]}-{partes[0]}"

    if fecha_estimada and '/' in fecha_estimada:
        partes = fecha_estimada.split('/')
        fecha_estimada = f"{partes[2]}-{partes[1]}-{partes[0]}"
    
    cur = get_cursor()
    try:
        # Construimos la consulta dinámicamente para no fallar si falta un dato
        update_fields = []
        params = []

        if id_parcela: update_fields.append("id_parcela = %s"); params.append(id_parcela)
        if id_cultivo: update_fields.append("id_cultivo = %s"); params.append(id_cultivo)
        if id_usuario is not None: update_fields.append("id_usuario = %s"); params.append(id_usuario if id_usuario != "" else None)
        if fecha_siembra: update_fields.append("fecha_siembra = %s"); params.append(fecha_siembra)
        if fecha_estimada is not None: update_fields.append("fecha_estimada_cosecha = %s"); params.append(fecha_estimada)
        if estado: update_fields.append("estado = %s"); params.append(estado)
        if observaciones is not None: update_fields.append("observaciones = %s"); params.append(observaciones)

        if not update_fields:
            return jsonify({"error": "No hay campos para actualizar"}), 400

        params.append(id_siembra)
        query = f"UPDATE siembras SET {', '.join(update_fields)} WHERE id_siembra = %s"
        
        cur.execute(query, tuple(params))
        mysql.connection.commit()
        
        return jsonify({"mensaje": f"Siembra {id_siembra} actualizada correctamente"}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()

@app.route('/api/siembras/<int:id_siembra>', methods=['DELETE'])
def delete_siembra(id_siembra):
    cur = get_cursor()
    try:
        query = "DELETE FROM siembras WHERE id_siembra = %s"
        cur.execute(query, (id_siembra,))
        mysql.connection.commit()
        return jsonify({"mensaje": f"Siembra {id_siembra} eliminada correctamente"}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()


# ==========================================
# MÓDULO 3: COSECHAS E HISTORIAL (API REST)
# ==========================================

@app.route('/api/cosechas', methods=['GET'])
def obtener_cosechas():
    cur = get_cursor()
    try:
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
        return jsonify(cosechas), 200
    finally:
        cur.close()


@app.route('/api/cosechas', methods=['POST'])
@jwt_required()
def registrar_cosecha():
    datos = request.get_json(silent=True) or {}
    id_siembra = datos.get('id_siembra')
    fecha_cosecha = datos.get('fecha_cosecha')
    cantidad_cosechada = datos.get('cantidad_cosechada')
    unidad = datos.get('unidad', 'kg')
    observaciones = datos.get('observaciones', '')
    finalizar_siembra = datos.get('finalizar_siembra', False)

    if not all([id_siembra, fecha_cosecha, cantidad_cosechada]):
        return jsonify({"error": "id_siembra, fecha_cosecha y cantidad_cosechada son obligatorios"}), 400

    cur = get_cursor()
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


@app.route('/api/cosechas/<int:id_cosecha>', methods=['PUT'])
@jwt_required()
def actualizar_cosecha(id_cosecha):
    datos = request.get_json(silent=True) or {}
    cur = get_cursor()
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


@app.route('/api/cosechas/<int:id_cosecha>', methods=['DELETE'])
@jwt_required()
def eliminar_cosecha(id_cosecha):
    cur = get_cursor()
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


@app.route('/api/cosechas/parcela/<int:id_parcela>', methods=['GET'])
def historial_por_parcela(id_parcela):
    cur = get_cursor()
    try:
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
        return jsonify(historial), 200
    finally:
        cur.close()


@app.route('/api/reportes/produccion', methods=['GET'])
def reporte_produccion():
    fecha_inicio = request.args.get('fecha_inicio')
    fecha_fin = request.args.get('fecha_fin')
    id_cultivo = request.args.get('id_cultivo')

    cur = get_cursor()
    try:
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
        return jsonify(reporte), 200
    finally:
        cur.close()

# ==========================================
# MÓDULO USUARIOS (CRUD COMPLETO)
# ==========================================

@app.route('/api/usuarios/<int:id_usuario>', methods=['GET'])
def get_usuario(id_usuario):
    cur = get_cursor()
    try:
        cur.execute(
            """
            SELECT id, nombre, apellido, email, telefono, fecha_nacimiento, genero
            FROM usuarios
            WHERE id = %s
            """,
            (id_usuario,)
        )
        usuario = cur.fetchone()
        if not usuario:
            return jsonify({"ok": False, "error": "Usuario no encontrado"}), 404
        return jsonify(usuario), 200
    except Exception as e:
        return jsonify({"ok": False, "error": "Error al obtener usuario", "detalle": str(e)}), 500
    finally:
        cur.close()


@app.route('/api/usuarios', methods=['POST'])
def crear_usuario():
    data = request.get_json(silent=True) or {}
    nombre = (data.get("nombre") or "").strip()
    apellido = (data.get("apellido") or "").strip()
    email = (data.get("email") or "").strip() or None
    telefono = (data.get("telefono") or "").strip() or None
    fecha_nacimiento = data.get("fecha_nacimiento") or None
    genero = (data.get("genero") or "").strip() or None

    if not nombre or not apellido:
        return jsonify({"ok": False, "error": "Nombre y apellido son obligatorios"}), 400

    cur = get_cursor()
    try:
        cur.execute(
            """
            INSERT INTO usuarios (nombre, apellido, email, telefono, fecha_nacimiento, genero)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (nombre, apellido, email, telefono, fecha_nacimiento, genero)
        )
        mysql.connection.commit()
        nuevo_id = cur.lastrowid

        cur.execute(
            """
            SELECT id, nombre, apellido, email, telefono, fecha_nacimiento, genero
            FROM usuarios
            WHERE id = %s
            """,
            (nuevo_id,)
        )
        creado = cur.fetchone()
        return jsonify({"ok": True, "mensaje": "Usuario creado", "usuario": creado}), 201
    except MySQLdb.IntegrityError as e:
        mysql.connection.rollback()
        if e.args and e.args[0] == 1062:
            return jsonify({"ok": False, "error": "Ya existe un usuario con ese email"}), 409
        return jsonify({"ok": False, "error": "Error de integridad en base de datos", "detalle": str(e)}), 400
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al crear usuario", "detalle": str(e)}), 500
    finally:
        cur.close()


@app.route('/api/usuarios/<int:id_usuario>', methods=['PUT'])
def actualizar_usuario_put(id_usuario):
    data = request.get_json(silent=True) or {}
    nombre = (data.get("nombre") or "").strip()
    apellido = (data.get("apellido") or "").strip()
    email = (data.get("email") or "").strip() or None
    telefono = (data.get("telefono") or "").strip() or None
    fecha_nacimiento = data.get("fecha_nacimiento") or None
    genero = (data.get("genero") or "").strip() or None

    if not nombre or not apellido:
        return jsonify({"ok": False, "error": "Nombre y apellido son obligatorios"}), 400

    cur = get_cursor()
    try:
        cur.execute("SELECT id FROM usuarios WHERE id = %s", (id_usuario,))
        if not cur.fetchone():
            return jsonify({"ok": False, "error": "Usuario no encontrado"}), 404

        cur.execute(
            """
            UPDATE usuarios
            SET nombre = %s, apellido = %s, email = %s, telefono = %s,
                fecha_nacimiento = %s, genero = %s
            WHERE id = %s
            """,
            (nombre, apellido, email, telefono, fecha_nacimiento, genero, id_usuario)
        )
        mysql.connection.commit()

        cur.execute(
            """
            SELECT id, nombre, apellido, email, telefono, fecha_nacimiento, genero
            FROM usuarios
            WHERE id = %s
            """,
            (id_usuario,)
        )
        actualizado = cur.fetchone()
        return jsonify({"ok": True, "mensaje": "Usuario actualizado", "usuario": actualizado}), 200
    except MySQLdb.IntegrityError as e:
        mysql.connection.rollback()
        if e.args and e.args[0] == 1062:
            return jsonify({"ok": False, "error": "Ya existe otro usuario con ese email"}), 409
        return jsonify({"ok": False, "error": "Error de integridad en base de datos", "detalle": str(e)}), 400
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al actualizar usuario", "detalle": str(e)}), 500
    finally:
        cur.close()


@app.route('/api/usuarios/<int:id_usuario>', methods=['PATCH'])
def actualizar_usuario_patch(id_usuario):
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({"ok": False, "error": "No se enviaron campos para actualizar"}), 400

    campos = []
    valores = []

    if "nombre" in data:
        nombre = (data["nombre"] or "").strip()
        if not nombre:
            return jsonify({"ok": False, "error": "El nombre no puede estar vacío"}), 400
        campos.append("nombre = %s")
        valores.append(nombre)

    if "apellido" in data:
        apellido = (data["apellido"] or "").strip()
        if not apellido:
            return jsonify({"ok": False, "error": "El apellido no puede estar vacío"}), 400
        campos.append("apellido = %s")
        valores.append(apellido)

    if "email" in data:
        email = (data["email"] or "").strip() or None
        campos.append("email = %s")
        valores.append(email)

    if "telefono" in data:
        telefono = (data["telefono"] or "").strip() or None
        campos.append("telefono = %s")
        valores.append(telefono)

    if "fecha_nacimiento" in data:
        campos.append("fecha_nacimiento = %s")
        valores.append(data["fecha_nacimiento"] or None)

    if "genero" in data:
        genero = (data["genero"] or "").strip() or None
        campos.append("genero = %s")
        valores.append(genero)

    if not campos:
        return jsonify({"ok": False, "error": "No se enviaron campos válidos"}), 400

    valores.append(id_usuario)

    cur = get_cursor()
    try:
        cur.execute("SELECT id FROM usuarios WHERE id = %s", (id_usuario,))
        if not cur.fetchone():
            return jsonify({"ok": False, "error": "Usuario no encontrado"}), 404

        cur.execute(f"UPDATE usuarios SET {', '.join(campos)} WHERE id = %s", tuple(valores))
        mysql.connection.commit()

        cur.execute(
            """
            SELECT id, nombre, apellido, email, telefono, fecha_nacimiento, genero
            FROM usuarios
            WHERE id = %s
            """,
            (id_usuario,)
        )
        actualizado = cur.fetchone()
        return jsonify({"ok": True, "mensaje": "Usuario actualizado parcialmente", "usuario": actualizado}), 200
    except MySQLdb.IntegrityError as e:
        mysql.connection.rollback()
        if e.args and e.args[0] == 1062:
            return jsonify({"ok": False, "error": "Ya existe otro usuario con ese email"}), 409
        return jsonify({"ok": False, "error": "Error de integridad en base de datos", "detalle": str(e)}), 400
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al actualizar parcialmente el usuario", "detalle": str(e)}), 500
    finally:
        cur.close()


@app.route('/api/usuarios/<int:id_usuario>', methods=['DELETE'])
def eliminar_usuario(id_usuario):
    cur = get_cursor()
    try:
        cur.execute("SELECT id FROM usuarios WHERE id = %s", (id_usuario,))
        if not cur.fetchone():
            return jsonify({"ok": False, "error": "Usuario no encontrado"}), 404

        cur.execute("SELECT COUNT(*) AS total FROM siembras WHERE id_usuario = %s", (id_usuario,))
        if cur.fetchone()["total"] > 0:
            return jsonify({
                "ok": False,
                "error": "No se puede eliminar el usuario porque tiene siembras asociadas"
            }), 400

        cur.execute("DELETE FROM usuarios WHERE id = %s", (id_usuario,))
        mysql.connection.commit()
        return jsonify({"ok": True, "mensaje": "Usuario eliminado", "id": id_usuario}), 200
    except Exception as e:
        mysql.connection.rollback()
        return jsonify({"ok": False, "error": "Error al eliminar usuario", "detalle": str(e)}), 500
    finally:
        cur.close()



if __name__ == '__main__':
    app.run(debug=True, port=5000)