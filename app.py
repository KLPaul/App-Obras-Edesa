import io, os, sqlite3
from datetime import date
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from flask import Flask, request, jsonify, Response, send_from_directory, send_file

app = Flask(__name__, static_folder=None)
PG = os.environ.get("DATABASE_URL")          # Postgres en Vercel; SQLite en su PC
CLAVE = os.environ.get("APP_PASSWORD")
EN_VERCEL = bool(os.environ.get("VERCEL"))
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "obras.db")

CAMPOS = ["vendedor", "zona", "fecha", "direccion", "referencias", "proyecto",
          "tipo_obra", "estado_obra", "constructora", "contacto", "telefono",
          "email", "ruc", "distribuidores", "otro_distribuidor", "notas",
          "proximo_seguimiento"]


def db():
    if PG:
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(PG, row_factory=dict_row)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def sql(texto):
    return texto.replace("?", "%s").replace(" LIKE ", " ILIKE ") if PG else texto


def crear_tabla():
    columnas = ", ".join(f"{c} TEXT NOT NULL DEFAULT ''" for c in CAMPOS)
    llave = "SERIAL PRIMARY KEY" if PG else "INTEGER PRIMARY KEY AUTOINCREMENT"
    with db() as con:
        con.execute(f"CREATE TABLE IF NOT EXISTS obras (id {llave}, {columnas})")


@app.before_request
def proteger():
    if EN_VERCEL and not (PG and CLAVE):
        return "Falta configurar DATABASE_URL o APP_PASSWORD", 503
    auth = request.authorization
    if CLAVE and not (auth and (auth.password or "").encode() == CLAVE.encode()):
        return Response("Ingrese la clave", 401, {"WWW-Authenticate": 'Basic realm="Obras"'})


def leer_datos():
    d = request.get_json(silent=True) or {}
    datos = {c: str(d.get(c, "")).strip() for c in CAMPOS}
    faltan = [c for c in ("vendedor", "fecha", "direccion", "telefono") if not datos[c]]
    if faltan:
        return None, "Falta completar: " + ", ".join(faltan)
    ruc = datos["ruc"]
    if ruc and not (ruc.isdigit() and len(ruc) == 13):
        return None, "El RUC debe tener 13 dígitos"
    return datos, None


def buscar(q):
    consulta, params = "SELECT * FROM obras", []
    if q:
        cols = ["vendedor", "zona", "direccion", "proyecto", "constructora", "contacto", "telefono"]
        consulta += " WHERE " + " OR ".join(f"{c} LIKE ?" for c in cols)
        params = [f"%{q}%"] * len(cols)
    with db() as con:
        return [dict(f) for f in con.execute(sql(consulta + " ORDER BY id DESC"), params)]


@app.get("/")
def inicio():
    return send_from_directory(WEB, "index.html")


@app.get("/static/<path:archivo>")
def archivos(archivo):
    return send_from_directory(WEB, archivo)


@app.get("/api/obras")
def listar():
    return jsonify(buscar(request.args.get("q", "").strip()))


@app.post("/api/obras")
def crear():
    datos, error = leer_datos()
    if error:
        return jsonify(error=error), 400
    marcas = ", ".join("?" * len(CAMPOS))
    with db() as con:
        cur = con.execute(sql(f"INSERT INTO obras ({', '.join(CAMPOS)}) VALUES ({marcas}) RETURNING id"),
                          list(datos.values()))
        nuevo = cur.fetchone()["id"]
    return jsonify(id=nuevo), 201


@app.put("/api/obras/<int:id>")
def editar(id):
    datos, error = leer_datos()
    if error:
        return jsonify(error=error), 400
    cambios = ", ".join(f"{c} = ?" for c in CAMPOS)
    with db() as con:
        cur = con.execute(sql(f"UPDATE obras SET {cambios} WHERE id = ?"), [*datos.values(), id])
    if not cur.rowcount:
        return jsonify(error="Ese registro no existe"), 404
    return jsonify(id=id)


@app.get("/exportar.xlsx")
def exportar():
    wb = Workbook()
    ws = wb.active
    ws.title = "Hoja1"
    columnas = [("ZONA / SECTOR", 16.3), ("FECHA REGISTRO", 17), ("DIRECCION", 30),
                ("NOMBRE PROYECTO", 24), ("TIPO OBRA", 16), ("ESTADO DE OBRA", 18),
                ("CONSTRUCTORA", 22), ("CLIENTE", 20), ("TELEFONO", 15),
                ("EMAIL", 26), ("RUC", 19), ("DISTRIBUIDOR", 22)]
    for i, (titulo, ancho) in enumerate(columnas, 1):
        c = ws.cell(1, i, titulo)
        c.fill = PatternFill("solid", fgColor="305496")
        c.font = Font(name="Calibri", size=11, color="FFFFFF")
        ws.column_dimensions[get_column_letter(i)].width = ancho

    for n, o in enumerate(reversed(buscar("")), 2):
        try:
            fecha = date.fromisoformat(o["fecha"])
        except ValueError:
            fecha = o["fecha"]
        direccion = ", ".join(filter(None, [o["direccion"], o["referencias"]]))
        distribuidor = ", ".join(filter(None, [o["distribuidores"], o["otro_distribuidor"]]))
        fila = [o["zona"].upper(), fecha, direccion.upper(), o["proyecto"].upper(),
                o["tipo_obra"].upper(), o["estado_obra"].upper(), o["constructora"].upper(),
                o["contacto"].upper(), o["telefono"], o["email"], o["ruc"],
                distribuidor.upper()]
        for i, valor in enumerate(fila, 1):
            c = ws.cell(n, i)
            if isinstance(valor, str):
                c.value = ILLEGAL_CHARACTERS_RE.sub("", valor)
                c.data_type = "s"   # siempre texto: conserva ceros y evita fórmulas
            else:
                c.value = valor
                c.number_format = "dd/mm/yyyy"

    salida = io.BytesIO()
    wb.save(salida)
    salida.seek(0)
    return send_file(salida, as_attachment=True, download_name="Registro_obras.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


if PG or not EN_VERCEL:
    crear_tabla()

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=5000)
