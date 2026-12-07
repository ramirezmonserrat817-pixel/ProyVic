import sqlite3
import hashlib
import json
import os
from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__, static_folder='static', static_url_path='/static')

# --- SEGURIDAD PARA RENDER Y PARA TU COMPU ---
SECRET_KEY = os.environ.get('SECRET_KEY')
# En Render sí es obligatorio, si no está, que falle
if not SECRET_KEY and os.environ.get('RENDER'):
    raise RuntimeError("Falta SECRET_KEY en variables de entorno de Render")
# En tu compu, si no hay, usa una solo para probar
if not SECRET_KEY:
    SECRET_KEY = 'clave-solo-para-probar-en-mi-compu'
app.secret_key = SECRET_KEY

ADMIN_USER = os.getenv('ADMIN_USER', 'admin')
ADMIN_PASS_HASH = os.getenv('ADMIN_PASS_HASH', '')
# En tu compu, si no tienes hash, usa contraseña de prueba: admin123
if not ADMIN_PASS_HASH and not os.environ.get('RENDER'):
    ADMIN_PASS_HASH = generate_password_hash('admin123')

DB_NAME = 'encuesta.db'

def get_db():
    conn = sqlite3.connect(DB_NAME, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS grupos (
        id TEXT PRIMARY KEY, grupo TEXT NOT NULL,
        carrera TEXT NOT NULL, semestre INTEGER NOT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS maestros (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        grupo_id TEXT NOT NULL, maestro TEXT NOT NULL,
        materias TEXT NOT NULL,
        FOREIGN KEY (grupo_id) REFERENCES grupos (id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS participantes (
        correo_hash TEXT PRIMARY KEY)''')
    c.execute('''CREATE TABLE IF NOT EXISTS evaluaciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        grupo_id TEXT NOT NULL, maestro_id INTEGER NOT NULL,
        calificacion REAL, comentarios TEXT,
        correo_hash TEXT,
        fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (grupo_id) REFERENCES grupos (id),
        FOREIGN KEY (maestro_id) REFERENCES maestros (id))''')
    cols = [r[1] for r in c.execute('PRAGMA table_info(evaluaciones)').fetchall()]
    if 'correo_hash' not in cols:
        c.execute('ALTER TABLE evaluaciones ADD COLUMN correo_hash TEXT')
    conn.commit()
    conn.close()

def llenar_grupos():
    conn = get_db()
    if conn.execute('SELECT COUNT(*) FROM grupos').fetchone()[0] > 0:
        conn.close()
        return
    grupos = [
        ('1A','1º A','Técnico en Robótica y Automatización',1),
        ('1B','1º B','Técnico en Arquitectura de Software',1),
        ('1C','1º C','Técnico en Contabilidad',1),
        ('1D','1º D','Técnico en Administración de Recursos Humanos',1),
        ('1E','1º E','Técnico en Inteligencia de Negocios',1),
        ('1AE','1º AE','Técnico en Enfermería General',1),
        ('1BE','1º BE','Técnico en Enfermería General',1),
        ('3ARA','3º ARA','Técnico en Robótica y Automatización',3),
        ('3AP','3º AP','Técnico en Programación',3),
        ('3AC','3º AC','Técnico en Contabilidad',3),
        ('3ARH','3º ARH','Técnico en Administración de Recursos Humanos',3),
        ('3AE','3º AE','Técnico en Enfermería General',3),
        ('3BE','3º BE','Técnico en Enfermería General',3),
        ('5AM','5º AM','Técnico en Mantenimiento Industrial',5),
        ('5AP','5º AP','Técnico en Programación',5),
        ('5AC','5º AC','Técnico en Contabilidad',5),
        ('5ARH','5º ARH','Técnico en Administración de Recursos Humanos',5),
        ('5AE','5º AE','Técnico en Enfermería General',5),
        ('5BE','5º BE','Técnico en Enfermería General',5),
    ]
    conn.executemany('INSERT INTO grupos (id, grupo, carrera, semestre) VALUES (?,?,?,?)', grupos)
    conn.commit()
    conn.close()

def llenar_maestros():
    conn = get_db()
    if conn.execute('SELECT COUNT(*) FROM maestros').fetchone()[0] > 0:
        conn.close()
        return
    maestros = [
        ('1A','Nancy Areli','Álgebra'),
        ('1A','Juan Pérez','Química'),
        ('1A','María López','Inglés I'),
        ('1A','Carlos Ruiz','Lógica'),
        ('1A','Ana Torres','Lectura y Redacción'),
        ('1B','Nancy Areli','Álgebra'),
        ('1B','Juan Pérez','Química'),
        ('1B','María López','Inglés I'),
        ('1B','Carlos Ruiz','Lógica'),
        ('1C','Nancy Areli','Álgebra'),
        ('1C','Pedro Sánchez','Contabilidad I'),
        ('1C','María López','Inglés I'),
        ('1D','Nancy Areli','Álgebra'),
        ('1D','Laura Gómez','Administración I'),
        ('1D','María López','Inglés I'),
        ('1E','Nancy Areli','Álgebra'),
        ('1E','Laura Gómez','Administración I'),
        ('1E','María López','Inglés I'),
        ('1AE','Rosa Méndez','Anatomía'),
        ('1AE','Nancy Areli','Álgebra'),
        ('1AE','María López','Inglés I'),
        ('1BE','Rosa Méndez','Anatomía'),
        ('1BE','Nancy Areli','Álgebra'),
        ('1BE','María López','Inglés I'),
        ('3ARA','Miguel Ángel','Robótica'),
        ('3ARA','Carlos Ruiz','Física'),
        ('3ARA','María López','Inglés III'),
        ('3AP','Miguel Ángel','Programación'),
        ('3AP','Carlos Ruiz','Física'),
        ('3AP','María López','Inglés III'),
        ('3AC','Pedro Sánchez','Contabilidad II'),
        ('3AC','Carlos Ruiz','Física'),
        ('3AC','María López','Inglés III'),
        ('3ARH','Laura Gómez','Administración II'),
        ('3ARH','Carlos Ruiz','Física'),
        ('3ARH','María López','Inglés III'),
        ('3AE','Rosa Méndez','Enfermería'),
        ('3AE','Carlos Ruiz','Física'),
        ('3BE','Rosa Méndez','Enfermería'),
        ('3BE','Carlos Ruiz','Física'),
        ('5AM','Miguel Ángel','Mantenimiento'),
        ('5AM','Carlos Ruiz','Física Aplicada'),
        ('5AP','Miguel Ángel','Programación Avanzada'),
        ('5AP','Pedro Sánchez','Base de Datos'),
        ('5AP','María López','Inglés V'),
        ('5AP','Carlos Ruiz','Matemáticas Aplicadas'),
        ('5AC','Pedro Sánchez','Contabilidad Avanzada'),
        ('5AC','María López','Inglés V'),
        ('5ARH','Laura Gómez','Recursos Humanos'),
        ('5ARH','María López','Inglés V'),
        ('5AE','Rosa Méndez','Enfermería Avanzada'),
        ('5AE','María López','Inglés V'),
        ('5BE','Rosa Méndez','Enfermería Avanzada'),
        ('5BE','María López','Inglés V'),
    ]
    conn.executemany('INSERT INTO maestros (grupo_id, maestro, materias) VALUES (?,?,?)', maestros)
    conn.commit()
    conn.close()

def guardar_evaluacion(data):
    grupo_id = data.get('grupo_id') or data.get('grupo')
    maestro_valor = data.get('maestro_id') or data.get('maestro')
    correo = (data.get('correo') or '').strip().lower()
    respuestas = {}
    valores = []
    for i in range(1, 11):
        v = data.get(f'pregunta{i}')
        if v:
            respuestas[f'pregunta{i}'] = int(v)
            valores.append(int(v))
    abiertas = {}
    for i in range(1, 6):
        texto = (data.get(f'abierta{i}') or '').strip()
        if texto:
            abiertas[f'abierta{i}'] = texto
    if data.get('calificacion'):
        calificacion = float(data.get('calificacion'))
    elif valores:
        calificacion = round(sum(valores) / len(valores), 2)
    else:
        calificacion = None
    comentario_libre = (data.get('comentarios') or data.get('comentario') or '').strip()
    if respuestas or abiertas:
        payload = {'cerradas': respuestas, 'abiertas': abiertas}
        if comentario_libre:
            payload['comentario_libre'] = comentario_libre
        comentarios = json.dumps(payload, ensure_ascii=False)
    else:
        comentarios = comentario_libre
    if not grupo_id or not maestro_valor or calificacion is None:
        return {'ok': False, 'error': 'Faltan grupo, maestro o calificación'}, 400
    if not correo:
        return {'ok': False, 'error': 'Falta el correo'}, 400
    correo_hash = hashlib.sha256(correo.encode()).hexdigest()
    conn = get_db()
    if str(maestro_valor).isdigit():
        maestro_id = int(maestro_valor)
    else:
        row = conn.execute('SELECT id FROM maestros WHERE grupo_id=? AND maestro=?', (grupo_id, maestro_valor)).fetchone()
        maestro_id = row[0] if row else None
    if not maestro_id:
        conn.close()
        return {'ok': False, 'error': 'Maestro no encontrado'}, 400
    ya = conn.execute('SELECT id FROM evaluaciones WHERE maestro_id=? AND correo_hash=?', (maestro_id, correo_hash)).fetchone()
    if ya:
        conn.close()
        return {'ok': False, 'error': 'Ya evaluaste a este maestro'}, 400
    conn.execute(
        'INSERT INTO evaluaciones (grupo_id, maestro_id, calificacion, comentarios, correo_hash) VALUES (?,?,?,?,?)',
        (grupo_id, maestro_id, calificacion, comentarios, correo_hash)
    )
    conn.execute('INSERT OR IGNORE INTO participantes (correo_hash) VALUES (?)', (correo_hash,))
    conn.commit()
    conn.close()
    return {'ok': True, 'mensaje': f'Guardado correctamente. Promedio: {calificacion}'}, 200

@app.route('/', methods=['GET', 'POST'])
def inicio():
    if request.method == 'POST':
        resultado, codigo = guardar_evaluacion(request.form)
        if resultado.get('ok'):
            return render_template('index.html', mensaje=resultado['mensaje'])
        return render_template('index.html', error=resultado['error'])
    return render_template('index.html')

@app.route('/api/grupos')
def api_grupos():
    conn = get_db()
    rows = conn.execute('SELECT id, grupo, carrera, semestre FROM grupos').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/grupos/<grupo_id>/maestros')
def api_maestros_por_grupo(grupo_id):
    conn = get_db()
    rows = conn.execute("SELECT id as maestro_id, id, maestro, materias FROM maestros WHERE grupo_id = ?", (grupo_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/maestros')
def api_maestros_query():
    grupo = request.args.get('grupo', '')
    if not grupo:
        return jsonify([])
    conn = get_db()
    rows = conn.execute("SELECT m.id as maestro_id, m.id as id, m.maestro, m.materias FROM maestros m LEFT JOIN grupos g ON m.grupo_id = g.id WHERE m.grupo_id = ? OR g.grupo = ?", (grupo, grupo)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/evaluar', methods=['POST'])
def api_evaluar():
    data = request.get_json(silent=True) or request.form
    resultado, codigo = guardar_evaluacion(data)
    return jsonify(resultado), codigo

@app.route('/admin')
def admin():
    return render_template('admin.html')

@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    data = request.get_json(silent=True) or {}
    password = data.get('password') or ''
    if ADMIN_PASS_HASH and check_password_hash(ADMIN_PASS_HASH, password):
        session['admin'] = True
        return jsonify({'ok': True})
    return jsonify({'ok': False, 'error': 'Contraseña incorrecta'}), 401

@app.route('/api/admin/logout', methods=['POST'])
def admin_logout():
    session.pop('admin', None)
    return jsonify({'ok': True})

@app.route('/api/admin/evaluaciones')
def admin_evaluaciones():
    if not session.get('admin'):
        return jsonify({'error': 'No autorizado'}), 401
    conn = get_db()
    rows = conn.execute('''
        SELECT e.id, e.calificacion as score, e.fecha as date, e.comentarios,
               m.maestro as teacher, m.materias,
               g.grupo as grupo_nombre, g.carrera
        FROM evaluaciones e
        LEFT JOIN maestros m ON e.maestro_id = m.id
        LEFT JOIN grupos g ON e.grupo_id = g.id
        ORDER BY e.id DESC
    ''').fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        cal = d.get('score') or 0
        d['score'] = round(float(cal) * 20, 1) if cal <= 5 else float(cal)
        d['department'] = d.get('carrera') or 'Sin departamento'
        if d['score'] >= 70:
            d['status'] = 'Completada'
        elif d['score'] >= 50:
            d['status'] = 'Pendiente'
        else:
            d['status'] = 'En observación'
        result.append(d)
    return jsonify(result)

@app.route('/api/admin/evaluaciones/<int:id>', methods=['DELETE'])
def admin_delete_evaluacion(id):
    if not session.get('admin'):
        return jsonify({'error': 'No autorizado'}), 401
    conn = get_db()
    conn.execute('DELETE FROM evaluaciones WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

@app.route('/api/admin/resumen')
def admin_resumen():
    if not session.get('admin'):
        return jsonify({'error': 'No autorizado'}), 401
    conn = get_db()
    rows = conn.execute('''
        SELECT m.maestro as teacher, m.materias, g.grupo as grupo_nombre,
               COUNT(e.id) as total, AVG(e.calificacion) as promedio
        FROM maestros m
        LEFT JOIN evaluaciones e ON e.maestro_id = m.id
        LEFT JOIN grupos g ON m.grupo_id = g.id
        GROUP BY m.id, m.maestro
        ORDER BY promedio DESC
    ''').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

init_db()
llenar_grupos()
llenar_maestros()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)