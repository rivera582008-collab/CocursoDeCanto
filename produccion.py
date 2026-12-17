from flask import Blueprint, render_template, request, jsonify,current_app
from db import conectar_bd
import os

produccion_bp = Blueprint("produccion", __name__, url_prefix="/produccion")

ESTADOS_REPERTORIO = ("Pendiente", "En escenario", "Cantó")
MOTIVOS_SALIDA = ("Eliminado por puntaje", "Retiro", "Descalificado")


def _conectar():
    return conectar_bd()


def _obtener_estado_gala():
    from app import estado_gala
    return estado_gala


def _participantes_conocidos(cursor, estado_gala):
    nombres = list(estado_gala.get("lista_participante", []))
    cursor.execute(
        "SELECT DISTINCT NombreParticpante FROM Participante "
        "WHERE NombreParticpante IS NOT NULL"
    )
    for fila in cursor.fetchall():
        if fila[0] and fila[0] not in nombres:
            nombres.append(fila[0])
    return sorted(nombres, key=lambda s: s.lower())


# --- 1. FICHA DE CONCURSANTES ---

@produccion_bp.route("/fichas")
def fichas():
    return render_template("produccion/fichas.html")


@produccion_bp.route("/api/fichas", methods=["GET"])
def api_listar_fichas():
    estado_gala = _obtener_estado_gala()
    try:
        con = _conectar()
        cursor = con.cursor()
        participantes = _participantes_conocidos(cursor, estado_gala)
        cursor.execute("""
            SELECT IdFicha, NombreArtistico, NombreReal, ArtistaImita,
                   Telefono, ContactoEmergencia, NotasInternas, FechaActualizacion
            FROM dbo.FichasConcursantes
            ORDER BY NombreArtistico ASC
        """)
        registros = []
        for f in cursor.fetchall():
            registros.append({
                "id": int(f[0]),
                "nombre_artistico": f[1],
                "nombre_real": f[2],
                "artista_imita": f[3],
                "telefono": f[4] or "",
                "contacto_emergencia": f[5] or "",
                "notas_internas": f[6] or "",
                "actualizado": f[7].strftime("%Y-%m-%d %H:%M") if f[7] else ""
            })
        con.close()
        return jsonify({"participantes": participantes, "fichas": registros})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@produccion_bp.route("/api/fichas", methods=["POST"])
def api_guardar_ficha():
    datos = request.get_json() or {}
    pin = datos.get("pin", "")
    if pin != current_app.config.get("PIN_ADMIN", ""):
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403
    nombre_artistico = datos.get("nombre_artistico", "").strip()
    nombre_real = datos.get("nombre_real", "").strip()
    artista_imita = datos.get("artista_imita", "").strip()
    telefono = datos.get("telefono", "").strip()
    contacto = datos.get("contacto_emergencia", "").strip()
    notas = datos.get("notas_internas", "").strip()

    if not nombre_artistico or not nombre_real or not artista_imita:
        return jsonify({
            "error": "Nombre artístico, nombre real y artista que imita son obligatorios."
        }), 400

    try:
        con = _conectar()
        cursor = con.cursor()
        cursor.execute(
            "SELECT IdFicha FROM dbo.FichasConcursantes WHERE NombreArtistico = ?",
            (nombre_artistico,)
        )
        existe = cursor.fetchone()
        if existe:
            cursor.execute("""
                UPDATE dbo.FichasConcursantes
                SET NombreReal = ?,
                    ArtistaImita = ?,
                    Telefono = ?,
                    ContactoEmergencia = ?,
                    NotasInternas = ?,
                    FechaActualizacion = SYSDATETIME()
                WHERE NombreArtistico = ?
            """, (nombre_real, artista_imita, telefono, contacto, notas, nombre_artistico))
            mensaje = f"Ficha de '{nombre_artistico}' actualizada sin alterar su nombre público."
        else:
            cursor.execute("""
                INSERT INTO dbo.FichasConcursantes
                    (NombreArtistico, NombreReal, ArtistaImita,
                     Telefono, ContactoEmergencia, NotasInternas)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (nombre_artistico, nombre_real, artista_imita, telefono, contacto, notas))
            mensaje = f"Ficha de '{nombre_artistico}' creada correctamente."
        con.commit()
        con.close()
        return jsonify({"mensaje": mensaje})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@produccion_bp.route("/api/fichas/eliminar", methods=["POST"])
def api_eliminar_ficha():
    datos = request.get_json() or {}
    pin = datos.get("pin", "")
    if pin != current_app.config.get("PIN_ADMIN", ""):
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403

    nombre_artistico = datos.get("nombre_artistico", "").strip()
    if not nombre_artistico:
        return jsonify({"error": "Falta el nombre artístico."}), 400

    try:
        con = _conectar()
        cursor = con.cursor()
        cursor.execute(
            "DELETE FROM dbo.FichasConcursantes WHERE NombreArtistico = ?",
            (nombre_artistico,)
        )
        eliminadas = cursor.rowcount
        con.commit()
        con.close()
        if not eliminadas:
            return jsonify({"error": "Ficha no encontrada."}), 404
        return jsonify({"mensaje": f"Ficha de '{nombre_artistico}' eliminada."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- 2. REGLAMENTO DE GALA ---

@produccion_bp.route("/reglamento")
def reglamento():
    return render_template("produccion/reglamento.html")


# --- 3. REPERTORIO / CANCIONES ---

@produccion_bp.route("/repertorio")
def repertorio():
    return render_template("produccion/repertorio.html")


@produccion_bp.route("/api/repertorio", methods=["GET"])
def api_listar_repertorio():
    estado_gala = _obtener_estado_gala()
    gala = request.args.get("gala", type=int) or int(estado_gala.get("numero_gala", 1))
    try:
        con = _conectar()
        cursor = con.cursor()
        participantes = _participantes_conocidos(cursor, estado_gala)
        cursor.execute("""
            SELECT IdRepertorio, NumeroGala, OrdenSalida, NombreArtistico,
                   TituloCancion, ArtistaOriginal, TipoPista, Tonalidad,
                   Microfono, Estado
            FROM dbo.RepertorioGala
            WHERE NumeroGala = ?
            ORDER BY OrdenSalida ASC, IdRepertorio ASC
        """, (gala,))
        temas = []
        for f in cursor.fetchall():
            temas.append({
                "id": int(f[0]),
                "gala": int(f[1]),
                "orden": int(f[2]),
                "nombre_artistico": f[3],
                "titulo": f[4],
                "artista_original": f[5],
                "tipo_pista": f[6] or "",
                "tonalidad": f[7] or "",
                "microfono": f[8] or "",
                "estado": f[9]
            })
        con.close()
        return jsonify({
            "gala": gala,
            "participantes": participantes,
            "repertorio": temas
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@produccion_bp.route("/api/repertorio", methods=["POST"])
def api_guardar_repertorio():
    estado_gala = _obtener_estado_gala()
    datos = request.get_json() or {}
    gala = int(datos.get("gala") or estado_gala.get("numero_gala", 1))
    orden_raw = datos.get("orden")
    nombre_artistico = datos.get("nombre_artistico", "").strip()
    titulo = datos.get("titulo", "").strip()
    artista_original = datos.get("artista_original", "").strip()
    tipo_pista = datos.get("tipo_pista", "").strip()
    tonalidad = datos.get("tonalidad", "").strip()
    microfono = datos.get("microfono", "").strip()
    estado = datos.get("estado", "Pendiente").strip()

    if not nombre_artistico or not titulo or not artista_original:
        return jsonify({
            "error": "Participante, título de la canción y artista original son obligatorios."
        }), 400
    if estado not in ESTADOS_REPERTORIO:
        return jsonify({"error": "Estado de repertorio no válido."}), 400

    try:
        con = _conectar()
        cursor = con.cursor()
        if orden_raw in (None, ""):
            cursor.execute(
                "SELECT ISNULL(MAX(OrdenSalida), 0) + 1 "
                "FROM dbo.RepertorioGala WHERE NumeroGala = ?",
                (gala,)
            )
            orden = int(cursor.fetchone()[0])
        else:
            orden = max(1, int(orden_raw))

        cursor.execute("""
            INSERT INTO dbo.RepertorioGala
                (NumeroGala, OrdenSalida, NombreArtistico, TituloCancion,
                 ArtistaOriginal, TipoPista, Tonalidad, Microfono, Estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            gala, orden, nombre_artistico, titulo, artista_original,
            tipo_pista, tonalidad, microfono, estado
        ))
        con.commit()
        con.close()
        return jsonify({
            "mensaje": f"Canción agregada en posición {orden}° para la Gala {gala}."
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@produccion_bp.route("/api/repertorio/estado", methods=["POST"])
def api_cambiar_estado_repertorio():
    datos = request.get_json() or {}
    item_id = datos.get("id")
    estado = datos.get("estado", "").strip()
    if not item_id or estado not in ESTADOS_REPERTORIO:
        return jsonify({"error": "Datos inválidos para actualizar el estado."}), 400

    try:
        con = _conectar()
        cursor = con.cursor()
        cursor.execute(
            "UPDATE dbo.RepertorioGala SET Estado = ? WHERE IdRepertorio = ?",
            (estado, int(item_id))
        )
        con.commit()
        con.close()
        return jsonify({"mensaje": f"Estado actualizado a '{estado}'."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# --- 4. ELIMINADOS / SENTENCIADOS ---

@produccion_bp.route("/eliminados")
def eliminados():
    return render_template("produccion/eliminados.html")


@produccion_bp.route("/api/eliminados", methods=["GET"])
def api_listar_eliminados():
    estado_gala = _obtener_estado_gala()
    gala = request.args.get("gala", type=int) or int(estado_gala.get("numero_gala", 1))
    cupo = request.args.get("cupo", type=int) or 2
    cupo = max(1, min(cupo, 10))

    try:
        con = _conectar()
        cursor = con.cursor()

        # Promedios más bajos de la gala (incluye empates en el puesto de corte)
        cursor.execute("""
            SELECT NombreParticpante, Promedio
            FROM Participante
            WHERE NumeroGala = ? AND YaCanto = 1
            ORDER BY Promedio ASC, NombreParticpante ASC
        """, (gala,))
        calificados = [
            {"nombre_artistico": f[0], "promedio": float(f[1] or 0)}
            for f in cursor.fetchall()
        ]
        sentenciados = []
        if calificados:
            limite = min(cupo, len(calificados))
            promedio_corte = calificados[limite - 1]["promedio"]
            sentenciados = [c for c in calificados if c["promedio"] <= promedio_corte]

        cursor.execute("""
            SELECT IdSalida, NombreArtistico, NumeroGala, UltimoPromedio,
                   Motivo, Repechaje, FechaRegistro
            FROM dbo.HistorialSalidas
            ORDER BY NumeroGala DESC, IdSalida DESC
        """)
        salidas = []
        for f in cursor.fetchall():
            salidas.append({
                "id": int(f[0]),
                "nombre_artistico": f[1],
                "gala": int(f[2]),
                "ultimo_promedio": float(f[3] or 0),
                "motivo": f[4],
                "repechaje": bool(f[5]),
                "fecha": f[6].strftime("%Y-%m-%d %H:%M") if f[6] else ""
            })

        participantes = _participantes_conocidos(cursor, estado_gala)
        con.close()
        return jsonify({
            "gala": gala,
            "cupo": cupo,
            "sentenciados": sentenciados,
            "salidas": salidas,
            "participantes": participantes
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@produccion_bp.route("/api/eliminados", methods=["POST"])
def api_registrar_salida():
    estado_gala = _obtener_estado_gala()
    datos = request.get_json() or {}
    nombre_artistico = datos.get("nombre_artistico", "").strip()
    gala = int(datos.get("gala") or estado_gala.get("numero_gala", 1))
    motivo = datos.get("motivo", "").strip()
    repechaje = 1 if datos.get("repechaje") else 0

    if not nombre_artistico or motivo not in MOTIVOS_SALIDA:
        return jsonify({"error": "Selecciona un participante y un motivo válido."}), 400

    try:
        con = _conectar()
        cursor = con.cursor()
        promedio_raw = datos.get("ultimo_promedio")
        if promedio_raw in (None, ""):
            cursor.execute("""
                SELECT TOP 1 Promedio
                FROM Participante
                WHERE NombreParticpante = ? AND YaCanto = 1 AND NumeroGala <= ?
                ORDER BY NumeroGala DESC
            """, (nombre_artistico, gala))
            fila = cursor.fetchone()
            ultimo_promedio = round(float(fila[0]), 2) if fila and fila[0] is not None else 0.0
        else:
            ultimo_promedio = round(float(promedio_raw), 2)

        cursor.execute("""
            INSERT INTO dbo.HistorialSalidas
                (NombreArtistico, NumeroGala, UltimoPromedio, Motivo, Repechaje)
            VALUES (?, ?, ?, ?, ?)
        """, (nombre_artistico, gala, ultimo_promedio, motivo, repechaje))
        con.commit()
        con.close()

        # Solo sale de la lista activa en memoria; sus notas en SQL Server quedan intactas
        lista_activa = estado_gala.get("lista_participante", [])
        if nombre_artistico in lista_activa and len(lista_activa) > 1:
            lista_activa.remove(nombre_artistico)
            if estado_gala["indice_actual"] >= len(lista_activa):
                estado_gala["indice_actual"] = 0
        from app import guardar_estado_gala
        guardar_estado_gala()
        return jsonify({
            "mensaje": f"Salida de '{nombre_artistico}' registrada; su historial de notas sigue intacto."
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@produccion_bp.route("/api/eliminados/editar", methods=["POST"])
def api_editar_salida():
    datos = request.get_json() or {}
    pin = datos.get("pin", "")
    if pin != current_app.config.get("PIN_ADMIN", ""):
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403

    id_raw = datos.get("id")
    if id_raw in (None, ""):
        return jsonify({"error": "Falta el ID de la salida."}), 400
    salida_id = int(id_raw)

    nombre_artistico = datos.get("nombre_artistico", "").strip()
    gala_raw = datos.get("gala")
    motivo = datos.get("motivo", "").strip()
    repechaje = 1 if datos.get("repechaje") else 0

    if not nombre_artistico or motivo not in MOTIVOS_SALIDA:
        return jsonify({"error": "Selecciona un participante y un motivo válido."}), 400
    if gala_raw in (None, ""):
        return jsonify({"error": "La gala de salida es obligatoria."}), 400
    gala = int(gala_raw)

    try:
        con = _conectar()
        cursor = con.cursor()
        promedio_raw = datos.get("ultimo_promedio")
        if promedio_raw in (None, ""):
            cursor.execute("""
                SELECT TOP 1 Promedio
                FROM Participante
                WHERE NombreParticpante = ? AND YaCanto = 1 AND NumeroGala <= ?
                ORDER BY NumeroGala DESC
            """, (nombre_artistico, gala))
            fila = cursor.fetchone()
            ultimo_promedio = round(float(fila[0]), 2) if fila and fila[0] is not None else 0.0
        else:
            ultimo_promedio = round(float(promedio_raw), 2)

        cursor.execute("""
            UPDATE dbo.HistorialSalidas
            SET NombreArtistico = ?,
                NumeroGala = ?,
                UltimoPromedio = ?,
                Motivo = ?,
                Repechaje = ?
            WHERE IdSalida = ?
        """, (nombre_artistico, gala, ultimo_promedio, motivo, repechaje, salida_id))
        actualizadas = cursor.rowcount
        con.commit()
        con.close()
        if not actualizadas:
            return jsonify({"error": "Registro de salida no encontrado."}), 404
        return jsonify({"mensaje": f"Salida de '{nombre_artistico}' actualizada correctamente."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@produccion_bp.route("/api/eliminados/eliminar", methods=["POST"])
def api_eliminar_salida():
    datos = request.get_json() or {}
    pin = datos.get("pin", "")
    if pin != current_app.config.get("PIN_ADMIN", ""):
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403

    id_raw = datos.get("id")
    if id_raw in (None, ""):
        return jsonify({"error": "Falta el ID de la salida."}), 400
    salida_id = int(id_raw)

    try:
        con = _conectar()
        cursor = con.cursor()
        cursor.execute(
            "DELETE FROM dbo.HistorialSalidas WHERE IdSalida = ?",
            (salida_id,)
        )
        eliminadas = cursor.rowcount
        con.commit()
        con.close()
        if not eliminadas:
            return jsonify({"error": "Registro de salida no encontrado."}), 404
        return jsonify({"mensaje": "Registro de salida eliminado del historial."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    

@produccion_bp.route("/api/eliminados/repechaje", methods=["POST"])
def api_toggle_repechaje():
    datos = request.get_json() or {}
    salida_id = datos.get("id")
    repechaje = 1 if datos.get("repechaje") else 0
    if not salida_id:
        return jsonify({"error": "ID de salida requerido."}), 400

    try:
        con = _conectar()
        cursor = con.cursor()
        cursor.execute(
            "UPDATE dbo.HistorialSalidas SET Repechaje = ? WHERE IdSalida = ?",
            (repechaje, int(salida_id))
        )
        con.commit()
        con.close()
        return jsonify({"mensaje": "Marca de repechaje actualizada."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@produccion_bp.route("/api/repertorio/editar", methods=["POST"])
def api_editar_repertorio():
    datos = request.get_json() or {}
    pin = datos.get("pin", "")
    if pin != current_app.config.get("PIN_ADMIN", ""):
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403

    id_raw = datos.get("id")
    if id_raw in (None, ""):
        return jsonify({"error": "Falta el ID de la canción."}), 400
    cancion_id = int(id_raw)

    orden_raw = datos.get("orden")
    nombre_artistico = datos.get("nombre_artistico", "").strip()
    titulo = datos.get("titulo", "").strip()
    artista_original = datos.get("artista_original", "").strip()
    tipo_pista = datos.get("tipo_pista", "").strip()
    tonalidad = datos.get("tonalidad", "").strip()
    microfono = datos.get("microfono", "").strip()
    estado = datos.get("estado", "Pendiente").strip()

    if not nombre_artistico or not titulo or not artista_original:
        return jsonify({
            "error": "Participante, título de la canción y artista original son obligatorios."
        }), 400
    if estado not in ESTADOS_REPERTORIO:
        return jsonify({"error": "Estado de repertorio no válido."}), 400

    orden = max(1, int(orden_raw)) if orden_raw not in (None, "") else 1

    try:
        con = _conectar()
        cursor = con.cursor()
        cursor.execute("""
            UPDATE dbo.RepertorioGala
            SET OrdenSalida = ?,
                NombreArtistico = ?,
                TituloCancion = ?,
                ArtistaOriginal = ?,
                TipoPista = ?,
                Tonalidad = ?,
                Microfono = ?,
                Estado = ?
            WHERE IdRepertorio = ?
        """, (
            orden, nombre_artistico, titulo, artista_original,
            tipo_pista, tonalidad, microfono, estado, cancion_id
        ))
        actualizadas = cursor.rowcount
        con.commit()
        con.close()
        if not actualizadas:
            return jsonify({"error": "Canción no encontrada."}), 404
        return jsonify({"mensaje": f"Canción '{titulo}' actualizada correctamente."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@produccion_bp.route("/api/repertorio/eliminar", methods=["POST"])
def api_eliminar_repertorio():
    datos = request.get_json() or {}
    pin = datos.get("pin", "")
    if pin != current_app.config.get("PIN_ADMIN", ""):
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403

    id_raw = datos.get("id")
    if id_raw in (None, ""):
        return jsonify({"error": "Falta el ID de la canción."}), 400
    cancion_id = int(id_raw)

    try:
        con = _conectar()
        cursor = con.cursor()
        cursor.execute(
            "DELETE FROM dbo.RepertorioGala WHERE IdRepertorio = ?",
            (cancion_id,)
        )
        eliminadas = cursor.rowcount
        con.commit()
        con.close()
        if not eliminadas:
            return jsonify({"error": "Canción no encontrada."}), 404
        return jsonify({"mensaje": "Canción eliminada del repertorio."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
