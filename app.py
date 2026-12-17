from flask import Flask, render_template, request, jsonify
from db import conectar_bd
import json
import copy
import os
from produccion import produccion_bp


app = Flask(__name__)
app.register_blueprint(produccion_bp)

def obtener_conexion():
    return conectar_bd()

estado_gala = {
    "votos_por_participante": {},
    "numero_gala": 1,
    "lista_participante": ["Yandel", "Don Omar", "Ozuna", "Plan B"],
    "indice_actual": 0,
    "mostrar_notas": False,
    "revelados_ranking": 0,
    "jueces": [
        {"id": 1, "nombre": "Raquel Vargas", "nota": None, "ya_voto": False},
        {"id": 2, "nombre": "José Peña", "nota": None, "ya_voto": False},
        {"id": 3, "nombre": "Sofía Portillo", "nota": None, "ya_voto": False}
    ]
}

ESTADO_INICIAL = copy.deepcopy(estado_gala)

def cargar_ultima_gala():
    try:
        con = obtener_conexion()
        cursor = con.cursor()
        cursor.execute("SELECT ISNULL(MAX(NumeroGala), 1) FROM Participante")
        ultima_gala = cursor.fetchone()[0]
        estado_gala["numero_gala"] = int(ultima_gala)

        cursor.execute(
            "SELECT NombreParticpante FROM Participante WHERE NumeroGala = ? ORDER BY IdParticipante ASC",
            (estado_gala["numero_gala"],)
        )
        filas = [f[0] for f in cursor.fetchall()]
        if filas:
            estado_gala["lista_participante"] = filas

        con.close()
        print(f"Gala Actual cargada: {estado_gala['numero_gala']}")
    except Exception as e:
        print("Error al cargar la última gala (usando valores por defecto):", e)

def cargar_estado_gala():
    global estado_gala
    try:
        con = obtener_conexion()
        cursor = con.cursor()
        cursor.execute("SELECT EstadoJson FROM dbo.EstadoGala WHERE Id = 1")
        fila = cursor.fetchone()
        con.close()
        if fila and fila[0]:
            guardado = json.loads(fila[0])
            estado_gala.clear()
            estado_gala.update({**copy.deepcopy(ESTADO_INICIAL), **guardado})
            print(f"Estado completo restaurado (Gala {estado_gala['numero_gala']})")
            return
    except Exception as e:
        print("No se pudo leer dbo.EstadoGala, usando respaldo:", e)

    cargar_ultima_gala()

def guardar_estado_gala():
    payload = json.dumps(estado_gala, ensure_ascii=False)
    con = obtener_conexion()
    cursor = con.cursor()
    cursor.execute("SELECT Id FROM dbo.EstadoGala WHERE Id = 1")
    if cursor.fetchone():
        cursor.execute(
            "UPDATE dbo.EstadoGala SET EstadoJson = ?, FechaActualizacion = SYSDATETIME() WHERE Id = 1",
            (payload,)
        )
    else:
        cursor.execute(
            "INSERT INTO dbo.EstadoGala (Id, EstadoJson) VALUES (1, ?)",
            (payload,)
        )
    con.commit()
    con.close()

cargar_estado_gala()

# --- RUTAS DE VISTAS ---

@app.route("/")
def inicio():
    # Menú rápido para no tener que escribir las rutas a mano
    return """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.9/dist/css/bootstrap.min.css" rel="stylesheet">
    <title>Yo Me Llamo - Panel Principal</title>
    <style>
        body {
            min-height: 100vh;
            background:
                radial-gradient(circle at 50% 0%, rgba(56, 189, 248, 0.24), transparent 46%),
                radial-gradient(circle at 82% 18%, rgba(245, 197, 66, 0.16), transparent 38%),
                radial-gradient(circle at 15% 85%, rgba(168, 85, 247, 0.14), transparent 40%),
                linear-gradient(165deg, #162447 0%, #0f172a 55%, #090e1a 100%);
            color: #f8fafc;
        }
        .hero-badge {
            background: rgba(245, 197, 66, 0.12);
            color: #f5c542;
            border: 1px solid rgba(245, 197, 66, 0.45);
            letter-spacing: 2px;
        }
        .hero-titulo {
            color: #f5c542;
            letter-spacing: 3px;
            text-shadow: 0 6px 28px rgba(245, 197, 66, 0.38);
        }
        .hero-subtitulo {
            color: #cbd5e1;
            max-width: 660px;
        }
        .menu-grid {
            max-width: 1240px;
        }
        .menu-card {
            background: linear-gradient(180deg, rgba(30, 41, 59, 0.84) 0%, rgba(15, 23, 42, 0.94) 100%);
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-top: 4px solid var(--acento, #f5c542);
            backdrop-filter: blur(10px);
            color: #f8fafc !important;
            transition: transform 0.28s ease, box-shadow 0.28s ease, border-color 0.28s ease;
        }
        .menu-card:hover {
            transform: translateY(-7px);
            border-color: var(--acento, #f5c542);
            box-shadow: 0 16px 34px rgba(0, 0, 0, 0.45);
            color: #f8fafc !important;
        }
        .icono-circulo {
            width: 58px;
            height: 58px;
            font-size: 28px;
            background: rgba(15, 23, 42, 0.8);
            border: 1px solid rgba(148, 163, 184, 0.24);
        }
        .menu-desc {
            color: #94a3b8;
            font-size: 13px;
            line-height: 1.4;
        }
        .tag-proximo {
            background: rgba(56, 189, 248, 0.14);
            color: #7dd3fc;
            border: 1px solid rgba(56, 189, 248, 0.32);
            font-size: 11px;
            letter-spacing: 0.5px;
        }
    </style>
</head>
<body class="py-4 py-md-5 px-3 m-0">

    <div class="container text-center mb-4 mb-md-5">
        <span class="hero-badge badge rounded-pill px-3 py-2 text-uppercase mb-3">
            ✨ Edición Especial en Vivo
        </span>
        <h1 class="display-4 fw-bold hero-titulo mb-2">
            🎤 YO ME LLAMO
        </h1>
        <p class="hero-subtitulo fs-6 mx-auto mb-0">
            Sistema oficial de votación, control de escenario, calificaciones en tiempo real y archivo histórico de cada gala.
        </p>
    </div>

    <div class="menu-grid mx-auto">
        <div class="row row-cols-1 row-cols-sm-2 row-cols-lg-5 g-3 g-md-4">

            <div class="col">
                <a href="/control" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #2ecc71;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">🎛️</div>
                        <h5 class="h6 fw-bold mb-2">Panel de Control</h5>
                        <p class="menu-desc mb-0">Manejo de escenario, jueces invitados y cierre de gala.</p>
                    </div>
                </a>
            </div>

            <div class="col">
                <a href="/juez" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #f5c542;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">⚖️</div>
                        <h5 class="h6 fw-bold mb-2">Cabina de Jueces</h5>
                        <p class="menu-desc mb-0">Registro rápido de calificaciones del 1.0 al 10.0.</p>
                    </div>
                </a>
            </div>

            <div class="col">
                <a href="/pantalla" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #38bdf8;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">📺</div>
                        <h5 class="h6 fw-bold mb-2">Pantalla Escenario</h5>
                        <p class="menu-desc mb-0">Vista en vivo del imitador, votos y promedio final.</p>
                    </div>
                </a>
            </div>

            <div class="col">
                <a href="/ranking" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #eab308;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">🏆</div>
                        <h5 class="h6 fw-bold mb-2">Tabla de Posiciones</h5>
                        <p class="menu-desc mb-0">Clasificación de la gala actual puesto por puesto.</p>
                    </div>
                </a>
            </div>

            <div class="col">
                <a href="/historial" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #a855f7;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">📋</div>
                        <h5 class="h6 fw-bold mb-2">Historial De Galas</h5>
                        <p class="menu-desc mb-0">Detalle por noche y acumulado en SQL Server.</p>
                    </div>
                </a>
            </div>

            <div class="col">
                <a href="/gestion" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #14b8a6;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">⚙️</div>
                        <h5 class="h6 fw-bold mb-2">Gestión De Participantes</h5>
                        <p class="menu-desc mb-0">Altas, edición y control de imitadores y jueces.</p>
                    </div>
                </a>
            </div>

            <div class="col">
                <a href="/produccion/fichas" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #0ea5e9;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">🪪</div>
                        <h5 class="h6 fw-bold mb-2">Ficha de Concursantes</h5>
                        <p class="menu-desc mb-2">Nombre real, teléfono y datos de inscripción.</p>
                        
                    </div>
                </a>
            </div>

            <div class="col">
                <a href="/produccion/reglamento" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #f97316;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">📘</div>
                        <h5 class="h6 fw-bold mb-2">Reglamento de Gala</h5>
                        <p class="menu-desc mb-2">Escala de notas, desempates y criterios de gala.</p>
                        
                    </div>
                </a>
            </div>

            <div class="col">
                <a href="/produccion/repertorio" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #ec4899;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">🎶</div>
                        <h5 class="h6 fw-bold mb-2">Repertorio / Canciones</h5>
                        <p class="menu-desc mb-2">Orden de salida, tema y pista de cada imitador.</p>
                        
                    </div>
                </a>
            </div>

            <div class="col">
                <a href="/produccion/eliminados" class="menu-card card h-100 text-decoration-none rounded-4 shadow-lg text-center p-3" style="--acento: #ef4444;">
                    <div class="card-body d-flex flex-column align-items-center justify-content-center p-2">
                        <div class="icono-circulo rounded-circle d-flex align-items-center justify-content-center mb-3">🚪</div>
                        <h5 class="h6 fw-bold mb-2">Eliminados / Sentenciados</h5>
                        <p class="menu-desc mb-2">Registro de riesgo, salidas y posibles repechajes.</p>
                        
                    </div>
                </a>
            </div>

        </div>
    </div>
</body>
</html>

    """

@app.route("/juez")
def vista_juez():
    return render_template("juez.html", jueces=estado_gala["jueces"])

@app.route("/pantalla")
def vista_pantalla():
    return render_template("pantalla.html")

@app.route("/control")
def vista_control():
    return render_template("control.html", estado=estado_gala)

@app.route("/ranking")
def vista_ranking():
    return render_template("ranking.html")

# --- RUTAS DE API / ACCIONES ---

def guardar_notas_participante_actual():
    notas = [float(j["nota"]) for j in estado_gala["jueces"]]
    suma_total = round(sum(notas), 2)
    promedio = round(suma_total / len(notas), 2)
    actual = estado_gala["lista_participante"][estado_gala["indice_actual"]]

    n1 = notas[0] if len(notas) > 0 else 0
    n2 = notas[1] if len(notas) > 1 else 0
    n3 = notas[2] if len(notas) > 2 else 0

    detalle_jueces = [
        {"nombre": j["nombre"], "nota": float(j["nota"])}
        for j in estado_gala["jueces"]
    ]
    notas_extra_json = json.dumps(detalle_jueces, ensure_ascii=False)

    con = obtener_conexion()
    cursor = con.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM Participante WHERE NombreParticpante = ? AND NumeroGala = ?",
        (actual, estado_gala["numero_gala"])
    )
    existe = cursor.fetchone()[0] > 0

    if existe:
        cursor.execute(
            """UPDATE Participante
               SET Nota1 = ?, Nota2 = ?, Nota3 = ?, SumaTotal = ?, Promedio = ?, YaCanto = 1, NotasExtra = ?
               WHERE NombreParticpante = ? AND NumeroGala = ?""",
            (n1, n2, n3, suma_total, promedio, notas_extra_json, actual, estado_gala["numero_gala"])
        )
    else:
        cursor.execute(
            """INSERT INTO Participante
               (NombreParticpante, Nota1, Nota2, Nota3, SumaTotal, Promedio, YaCanto, NumeroGala, NotasExtra)
               VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)""",
            (actual, n1, n2, n3, suma_total, promedio, estado_gala["numero_gala"], notas_extra_json)
        )

    con.commit()
    con.close()

def cargar_votos_del_turno():
    actual = estado_gala["lista_participante"][estado_gala["indice_actual"]]
    votos_turno = estado_gala["votos_por_participante"].get(actual, {})

    for j in estado_gala["jueces"]:
        if j["id"] in votos_turno:
            j["nota"] = votos_turno[j["id"]]
            j["ya_voto"] = True
        else:
            j["nota"] = None
            j["ya_voto"] = False

    estado_gala["mostrar_notas"] = bool(estado_gala["jueces"]) and all(
        j["ya_voto"] for j in estado_gala["jueces"]
    )




@app.route("/votar", methods=["POST"])
def recibir_voto():
    datos = request.get_json()
    juez_id = int(datos["id"])
    nota = float(datos["nota"])

    if nota < 1 or nota > 10:
        return jsonify({"error": "La nota debe ser entre 1 y 10"}), 400

    juez_encontrado = None
    for juez in estado_gala["jueces"]:
        if juez["id"] == juez_id:
            juez_encontrado = juez
            break

    if not juez_encontrado:
        return jsonify({"error": "Juez no encontrado"}), 404

    if juez_encontrado["ya_voto"]:
        return jsonify({"error": "Ya votaste por este participante. Espera al siguiente."}), 400

    juez_encontrado["nota"] = nota
    juez_encontrado["ya_voto"] = True

    actual = estado_gala["lista_participante"][estado_gala["indice_actual"]]
    estado_gala["votos_por_participante"].setdefault(actual, {})[juez_encontrado["id"]] = nota


    if all(j["ya_voto"] for j in estado_gala["jueces"]):
        try:
            guardar_notas_participante_actual()
            estado_gala["mostrar_notas"] = True
            return jsonify({"mensaje": f"Voto guardado ({juez_encontrado['nombre']}). ¡Todos votaron y se guardó en SQL!"})
        except Exception as e:
            return jsonify({"error": f"Voto registrado, pero falló SQL: {str(e)}"}), 500
    guardar_estado_gala()

    return jsonify({"mensaje": f"Voto guardado para {juez_encontrado['nombre']}. Ya no puede editarse en este turno."})


@app.route("/revelar", methods=["POST"])
def revelar_notas():
    if not all(j["ya_voto"] for j in estado_gala["jueces"]):
        return jsonify({"error": "Aún faltan jueces por votar"}), 400

    estado_gala["mostrar_notas"] = True

    notas = [j["nota"] for j in estado_gala["jueces"]]
    suma_total = round(sum(notas), 2)
    promedio = round(suma_total / len(notas), 2)
    actual = estado_gala["lista_participante"][estado_gala["indice_actual"]]

    # Aseguramos 3 valores para las columnas Nota1, Nota2, Nota3 de SQL Server
    n1 = notas[0] if len(notas) > 0 else 0
    n2 = notas[1] if len(notas) > 1 else 0
    n3 = notas[2] if len(notas) > 2 else 0

    detalle_jueces = [
        {"nombre": j["nombre"], "nota": float(j["nota"])}
        for j in estado_gala["jueces"]
    ]
    notas_extra_json = json.dumps(detalle_jueces, ensure_ascii=False)


    try:
        con = obtener_conexion()
        cursor = con.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM Participante WHERE NombreParticpante = ? AND NumeroGala = ?",
            (actual,estado_gala["numero_gala"])
        )
        existe = cursor.fetchone()[0] > 0

        if existe:

            cursor.execute(
                """UPDATE Participante 
                    SET Nota1 = ?, Nota2 = ?, Nota3 = ?, SumaTotal = ?, Promedio = ?, YaCanto = 1,  NotasExtra = ?
                    WHERE NombreParticpante = ? AND NumeroGala = ?""",
                (n1, n2, n3, suma_total, promedio, notas_extra_json, actual, estado_gala["numero_gala"])
            )
        else:
            cursor.execute(
                """INSERT INTO Participante (NombreParticpante,Nota1,Nota2,Nota3,SumaTotal,Promedio,YaCanto,NumeroGala, NotasExtra)
                    VALUES (?,?,?,?,?,?,1,?)""",
                (actual,n1,n2,n3,suma_total,promedio,estado_gala["numero_gala"], notas_extra_json)
            )
        con.commit()
        con.close()
    except Exception as e:
        return jsonify({"error": f"Error en base de datos: {str(e)}"}), 500
    guardar_estado_gala()
    return jsonify({"mensaje": "¡Notas reveladas!"})

@app.route("/estado")
def obtener_estado():
    promedio = 0
    if estado_gala["mostrar_notas"] and estado_gala["jueces"]:
        suma = sum(j["nota"] or 0 for j in estado_gala["jueces"])
        promedio = round(suma / len(estado_gala["jueces"]), 2)

    actual = estado_gala["lista_participante"][estado_gala["indice_actual"]]
    gala_actual = estado_gala["numero_gala"]

    ranking = []
    try:
        con = obtener_conexion()
        cursor = con.cursor()
        cursor.execute(
            """SELECT NombreParticpante, Nota1, Nota2, Nota3, SumaTotal, Promedio, NotasExtra
               FROM Participante
               WHERE YaCanto = 1 AND NumeroGala = ?
               ORDER BY Promedio DESC""",
            (gala_actual,)
        )

        jueces_act = estado_gala["jueces"]
        nombre_j1 = jueces_act[0]["nombre"] if len(jueces_act) > 0 else "Juez 1"
        nombre_j2 = jueces_act[1]["nombre"] if len(jueces_act) > 1 else "Juez 2"
        nombre_j3 = jueces_act[2]["nombre"] if len(jueces_act) > 2 else "Juez 3"

        for fila in cursor.fetchall():
            detalle = None
            if fila[6]:
                try:
                    detalle = json.loads(fila[6])
                except Exception:
                    detalle = None

            if not detalle:
                detalle = [
                    {"nombre": nombre_j1, "nota": float(fila[1] or 0)},
                    {"nombre": nombre_j2, "nota": float(fila[2] or 0)},
                    {"nombre": nombre_j3, "nota": float(fila[3] or 0)},
                ]

            ranking.append({
                "nombre": fila[0],
                "n1": float(fila[1] or 0),
                "n2": float(fila[2] or 0),
                "n3": float(fila[3] or 0),
                "suma": float(fila[4] or 0),
                "promedio": float(fila[5] or 0),
                "detalle_jueces": detalle
            })
        con.close()
    except Exception as e:
        print("Error consultando ranking:", e)

    
    return jsonify({
        "numero_gala": gala_actual,
        "participante": actual,
        "mostrar_notas": estado_gala["mostrar_notas"],
        "jueces": estado_gala["jueces"],
        "revelados_ranking": estado_gala["revelados_ranking"],
        "total_participantes": len(estado_gala["lista_participante"]),
        "lista_participante": estado_gala["lista_participante"],
        "promedio": promedio,
        "ranking": ranking
    })

@app.route("/siguiente_participante", methods=["POST"])
def siguiente_participante():
    if estado_gala["indice_actual"] + 1 < len(estado_gala["lista_participante"]):
        estado_gala["indice_actual"] += 1
        cargar_votos_del_turno()
        nuevo = estado_gala["lista_participante"][estado_gala["indice_actual"]]
        return jsonify({"mensaje": "En escenario: " + nuevo})
    guardar_estado_gala()
    return jsonify({"error": "Ya pasaron todos los participantes"}), 400

@app.route("/anterior_participante", methods=["POST"])
def anterior_participante():
    if estado_gala["indice_actual"] > 0:
        estado_gala["indice_actual"] -= 1
        cargar_votos_del_turno()
        anterior = estado_gala["lista_participante"][estado_gala["indice_actual"]]
        return jsonify({"mensaje": "En escenario: " + anterior})
    guardar_estado_gala()
    return jsonify({"error": "Ya estás en el primer participante"}), 400



@app.route("/agregar-juez", methods=["POST"])
def agregar_juez():
    datos = request.get_json()
    nombre = datos.get("nombre", "").strip()
    if not nombre:
        return jsonify({"error": "El nombre no puede estar vacío"}), 400

    nuevo_id = max([j["id"] for j in estado_gala["jueces"]], default=0) + 1
    estado_gala["jueces"].append({
        "id": nuevo_id,
        "nombre": nombre,
        "nota": None,
        "ya_voto": False
    })
    guardar_estado_gala()
    return jsonify({"mensaje": f"Juez {nombre} agregado"})

@app.route("/nueva_gala", methods=["POST"])
def nueva_gala():
    estado_gala["indice_actual"] = 0
    estado_gala["mostrar_notas"] = False
    estado_gala["revelados_ranking"] = 0
    estado_gala["votos_por_participante"] = {}
    estado_gala["numero_gala"] += 1

    for j in estado_gala["jueces"]:
        j["nota"] = None
        j["ya_voto"] = False

    try:
        con = obtener_conexion()
        cursor = con.cursor()
        for participante in estado_gala["lista_participante"]:
            cursor.execute(
                """INSERT INTO Participante 
                   (NombreParticpante, Nota1, Nota2, Nota3, SumaTotal, Promedio, YaCanto, NumeroGala) 
                   VALUES (?, 0, 0, 0, 0, 0, 0, ?)""",
                (participante, estado_gala["numero_gala"])
            )
        con.commit()
        con.close()
    except Exception as e:
        return jsonify({"error": f"Error al crear nueva gala en BD: {str(e)}"}), 500
    guardar_estado_gala()
    return jsonify({"mensaje": f"¡Gala {estado_gala['numero_gala']} iniciada!"})

@app.route("/revelar_puesto", methods=["POST"])
def revelar_puesto():
    total = len(estado_gala["lista_participante"])
    if estado_gala["revelados_ranking"] < total:
        estado_gala["revelados_ranking"] += 1
        return jsonify({"revelados": estado_gala["revelados_ranking"]})
    guardar_estado_gala()
    return jsonify({"error": "Ya se revelaron todos los puestos"}), 400

@app.route("/historial")
def vista_historial():
    return render_template("historial.html")

@app.route("/api/historial")
def api_historial():
    try:
        con = obtener_conexion()
        cursor = con.cursor()

        cursor.execute( """
            SELECT NumeroGala, NombreParticpante, Nota1, Nota2, Nota3, SumaTotal, Promedio, NotasExtra
            FROM Participante
            WHERE YaCanto = 1
            ORDER BY NumeroGala ASC, Promedio DESC
        """ )
        filas = []
        for f in cursor.fetchall():
            jueces_actuales = estado_gala["jueces"]
            nombre_j1 = jueces_actuales[0]["nombre"] if len(jueces_actuales) > 0 else "Juez 1"
            nombre_j2 = jueces_actuales[1]["nombre"] if len(jueces_actuales) > 1 else "Juez 2"
            nombre_j3 = jueces_actuales[2]["nombre"] if len(jueces_actuales) > 2 else "Juez 3"

            detalle = json.loads(f[7]) if f[7] else [
                {"nombre": nombre_j1, "nota": float(f[2] or 0)},
                {"nombre": nombre_j2, "nota": float(f[3] or 0)},
                {"nombre": nombre_j3, "nota": float(f[4] or 0)},
            ]
            filas.append({
                "gala": int(f[0]),
                "nombre": f[1] or "Sin nombre",
                "n1": float(f[2] or 0),
                "n2": float(f[3] or 0),
                "n3": float(f[4] or 0),
                "suma": float(f[5] or 0),
                "promedio": float(f[6] or 0),
                "detalle_jueces": detalle
            })

        con.close()
        return jsonify({"registros": filas})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


PIN_ADMIN = os.environ.get("PIN_ADMIN", "1234")
app.config["PIN_ADMIN"] = PIN_ADMIN  # PIN de seguridad para ediciones delicadas

@app.route("/gestion")
def vista_gestion():
    return render_template("gestion.html")

# --- CRUD PARTICIPANTES ---

@app.route("/api/participantes", methods=["POST"])
def crud_agregar_participante():
    datos = request.get_json()
    nombre = datos.get("nombre", "").strip()
    if not nombre:
        return jsonify({"error": "El nombre no puede estar vacío"}), 400
    if nombre in estado_gala["lista_participante"]:
        return jsonify({"error": "Ese participante ya está en la gala actual"}), 400

    estado_gala["lista_participante"].append(nombre)

    try:
        con = obtener_conexion()
        cursor = con.cursor()
        cursor.execute(
            """INSERT INTO Participante 
               (NombreParticpante, Nota1, Nota2, Nota3, SumaTotal, Promedio, YaCanto, NumeroGala) 
               VALUES (?, 0, 0, 0, 0, 0, 0, ?)""",
            (nombre, estado_gala["numero_gala"])
        )
        con.commit()
        con.close()
    except Exception as e:
        return jsonify({"error": f"Error en BD: {str(e)}"}), 500
    guardar_estado_gala()
    return jsonify({"mensaje": f"Participante '{nombre}' agregado a la Gala {estado_gala['numero_gala']}"})

@app.route("/api/participantes/editar", methods=["POST"])
def crud_editar_participante():
    datos = request.get_json()
    pin = datos.get("pin", "")
    if pin != PIN_ADMIN:
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403

    nombre_viejo = datos.get("nombre_viejo", "").strip()
    nombre_nuevo = datos.get("nombre_nuevo", "").strip()
    if not nombre_nuevo:
        return jsonify({"error": "El nuevo nombre no puede estar vacío"}), 400

    # Actualiza en la lista activa en memoria
    if nombre_viejo in estado_gala["lista_participante"]:
        idx = estado_gala["lista_participante"].index(nombre_viejo)
        estado_gala["lista_participante"][idx] = nombre_nuevo

    # Actualiza el nombre en el historial de SQL Server para mantener consistencia
    try:
        con = obtener_conexion()
        cursor = con.cursor()
        cursor.execute(
            "UPDATE Participante SET NombreParticpante = ? WHERE NombreParticpante = ?",
            (nombre_nuevo, nombre_viejo)
        )
        con.commit()
        con.close()
    except Exception as e:
        return jsonify({"error": f"Error en BD: {str(e)}"}), 500
    guardar_estado_gala()
    return jsonify({"mensaje": f"Nombre actualizado: '{nombre_viejo}' ➔ '{nombre_nuevo}'"})

@app.route("/api/participantes/eliminar", methods=["POST"])
def crud_eliminar_participante():
    datos = request.get_json() or {}
    pin = datos.get("pin", "")
    if pin != PIN_ADMIN:
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403

    nombre = datos.get("nombre", "").strip()

    if len(estado_gala["lista_participante"]) <= 1:
        return jsonify({"error": "Debe quedar al menos 1 participante activo"}), 400

    if nombre in estado_gala["lista_participante"]:
        estado_gala["lista_participante"].remove(nombre)
        if estado_gala["indice_actual"] >= len(estado_gala["lista_participante"]):
            estado_gala["indice_actual"] = 0

    try:
        con = obtener_conexion()
        cursor = con.cursor()
        # Si aún no ha cantado en la gala actual (YaCanto = 0), borramos su fila pendiente de esta gala.
        # Si ya cantó en esta gala o en galas anteriores (YaCanto = 1), SE CONSERVA su historial intacto.
        cursor.execute(
            "DELETE FROM Participante WHERE NombreParticpante = ? AND NumeroGala = ? AND YaCanto = 0",
            (nombre, estado_gala["numero_gala"])
        )
        con.commit()
        con.close()
    except Exception as e:
        return jsonify({"error": f"Error en BD: {str(e)}"}), 500
    guardar_estado_gala()
    return jsonify({"mensaje": f"'{nombre}' fue eliminado de la competencia activa (su historial pasado sigue intacto)."})
# --- CRUD JUECES ---

@app.route("/api/jueces/editar", methods=["POST"])
def crud_editar_juez():
    datos = request.get_json()
    pin = datos.get("pin", "")
    if pin != PIN_ADMIN:
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403

    juez_id = int(datos.get("id"))
    nuevo_nombre = datos.get("nombre", "").strip()
    if not nuevo_nombre:
        return jsonify({"error": "El nombre no puede estar vacío"}), 400

    for j in estado_gala["jueces"]:
        if j["id"] == juez_id:
            j["nombre"] = nuevo_nombre
            guardar_estado_gala()
            return jsonify({"mensaje": f"Juez actualizado a '{nuevo_nombre}'"})
    return jsonify({"error": "Juez no encontrado"}), 404

@app.route("/api/jueces/eliminar", methods=["POST"])
def crud_eliminar_juez():
    datos = request.get_json() or {}
    pin = datos.get("pin", "")
    if pin != PIN_ADMIN:
        return jsonify({"error": "🔒 PIN de administrador incorrecto"}), 403

    juez_id = int(datos.get("id"))

    if len(estado_gala["jueces"]) <= 1:
        return jsonify({"error": "Debe haber al menos 1 juez en el panel"}), 400

    estado_gala["jueces"] = [j for j in estado_gala["jueces"] if j["id"] != juez_id]
    guardar_estado_gala()
    return jsonify({"mensaje": "Juez retirado del panel actual"})


if __name__ == "__main__":
    app.run(debug=True)

