"""Almacén de cuentas y datos. SQLite por defecto (sin configurar nada).
Para Cloud Run con datos persistentes: STORE=firestore y GOOGLE_CLOUD_PROJECT."""
import hashlib
import base64
import zlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path

SESION_DIAS = 90
MAX_DATOS = 8 * 1024 * 1024
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _serializar_datos(datos: dict) -> str:
    raw = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    packed = zlib.compress(raw, level=6)
    return "z:" + base64.b64encode(packed).decode("ascii") if len(packed) < len(raw) * 0.9 else raw.decode("utf-8")

def _deserializar_datos(valor: str) -> dict:
    if isinstance(valor, str) and valor.startswith("z:"):
        valor = zlib.decompress(base64.b64decode(valor[2:])).decode("utf-8")
    return json.loads(valor)


class Conflicto(Exception):
    def __init__(self, version, datos):
        self.version, self.datos = version, datos


def hash_clave(clave: str, sal: bytes | None = None):
    sal = sal or secrets.token_bytes(16)
    h = hashlib.pbkdf2_hmac("sha256", clave.encode(), sal, 200_000)
    return sal.hex(), h.hex()


def clave_ok(clave: str, sal_hex: str, h_hex: str) -> bool:
    _, h = hash_clave(clave, bytes.fromhex(sal_hex))
    return hmac.compare_digest(h, h_hex)


def _th(tok: str) -> str:  # solo guardamos el hash del token
    return hashlib.sha256(tok.encode()).hexdigest()


class Sqlite:
    def __init__(self, ruta: str):
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
        self.ruta, self.lock = ruta, threading.Lock()
        with self._c() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS usuarios(id TEXT PRIMARY KEY, correo TEXT UNIQUE, sal TEXT, hash TEXT, perfil TEXT, creado REAL);
            CREATE TABLE IF NOT EXISTS sesiones(th TEXT PRIMARY KEY, uid TEXT, exp REAL);
            CREATE TABLE IF NOT EXISTS datos(uid TEXT PRIMARY KEY, version INTEGER, json TEXT, mod REAL);""")

    def _c(self):
        c = sqlite3.connect(self.ruta, timeout=10)
        c.row_factory = sqlite3.Row
        return c

    def usuario_por_correo(self, correo):
        with self._c() as c:
            r = c.execute("SELECT * FROM usuarios WHERE correo=?", (correo,)).fetchone()
        return dict(r) if r else None

    def usuario(self, uid):
        with self._c() as c:
            r = c.execute("SELECT * FROM usuarios WHERE id=?", (uid,)).fetchone()
        return dict(r) if r else None

    def crear_usuario(self, uid, correo, sal, h, perfil):
        try:
            with self.lock, self._c() as c:
                c.execute("INSERT INTO usuarios VALUES(?,?,?,?,?,?)", (uid, correo, sal, h, json.dumps(perfil), time.time()))
            return True
        except sqlite3.IntegrityError:
            return False

    def guardar_perfil(self, uid, perfil):
        with self.lock, self._c() as c:
            c.execute("UPDATE usuarios SET perfil=? WHERE id=?", (json.dumps(perfil), uid))

    def crear_sesion(self, tok, uid):
        with self.lock, self._c() as c:
            c.execute("DELETE FROM sesiones WHERE exp<?", (time.time(),))
            c.execute("INSERT INTO sesiones VALUES(?,?,?)", (_th(tok), uid, time.time() + SESION_DIAS * 86400))

    def uid_de_sesion(self, tok):
        with self._c() as c:
            r = c.execute("SELECT uid,exp FROM sesiones WHERE th=?", (_th(tok),)).fetchone()
        return r["uid"] if r and r["exp"] > time.time() else None

    def borrar_sesion(self, tok):
        with self.lock, self._c() as c:
            c.execute("DELETE FROM sesiones WHERE th=?", (_th(tok),))

    def leer_datos(self, uid):
        with self._c() as c:
            r = c.execute("SELECT version,json FROM datos WHERE uid=?", (uid,)).fetchone()
        if not r:
            return 0, {"c": []}
        return r["version"], _deserializar_datos(r["json"])

    def escribir_datos(self, uid, base, datos):
        """Versión optimista: solo escribe si `base` es la versión que el cliente vio."""
        txt = _serializar_datos(datos)
        with self.lock, self._c() as c:
            r = c.execute("SELECT version,json FROM datos WHERE uid=?", (uid,)).fetchone()
            actual = r["version"] if r else 0
            if actual != base:
                raise Conflicto(actual, _deserializar_datos(r["json"]) if r else {"c": []})
            c.execute("INSERT OR REPLACE INTO datos VALUES(?,?,?,?)", (uid, actual + 1, txt, time.time()))
            return actual + 1


class Firestore:
    """Almacén Firestore. Los datos grandes se dividen en partes < 1 MiB.

    Colecciones: rumbo_usuarios, rumbo_sesiones y rumbo_datos.
    Cada documento rumbo_datos/{uid} guarda versión y número de partes;
    el contenido se guarda en su subcolección `partes`.
    """
    TAM_PARTE = 700 * 1024  # margen amplio frente al límite de 1 MiB por documento

    def __init__(self):
        from google.cloud import firestore
        project = os.getenv("GOOGLE_CLOUD_PROJECT")
        cred_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()
        if cred_json:
            from google.oauth2 import service_account
            try:
                info = json.loads(cred_json)
            except json.JSONDecodeError as exc:
                raise RuntimeError("FIREBASE_SERVICE_ACCOUNT_JSON no contiene JSON válido.") from exc
            credentials = service_account.Credentials.from_service_account_info(info)
            project = project or info.get("project_id")
            self.fs = firestore.Client(project=project, credentials=credentials)
        else:
            # En Google Cloud se utiliza Application Default Credentials.
            self.fs = firestore.Client(project=project)
        self.firestore = firestore

    def usuario_por_correo(self, correo):
        for d in self.fs.collection("rumbo_usuarios").where("correo", "==", correo).limit(1).stream():
            return d.to_dict()
        return None

    def usuario(self, uid):
        d = self.fs.collection("rumbo_usuarios").document(uid).get()
        return d.to_dict() if d.exists else None

    def crear_usuario(self, uid, correo, sal, h, perfil):
        if self.usuario_por_correo(correo):
            return False
        clave_correo = hashlib.sha256(
            correo.strip().lower().encode("utf-8")
        ).hexdigest()
        indice = self.fs.collection("rumbo_correos").document(clave_correo)
        usuario = self.fs.collection("rumbo_usuarios").document(uid)
        @self.firestore.transactional
        def tx(t):
            existente = indice.get(transaction=t)
            if existente.exists:
                return False
            t.create(indice, {"uid": uid})
            t.create(usuario, {
                "id": uid,
                "correo": correo,
                "sal": sal,
                "hash": h,
                "perfil": json.dumps(perfil),
                "creado": time.time()
            })
            return True
        return tx(self.fs.transaction())

    def guardar_perfil(self, uid, perfil):
        self.fs.collection("rumbo_usuarios").document(uid).update({"perfil": json.dumps(perfil)})

    def crear_sesion(self, tok, uid):
        self.fs.collection("rumbo_sesiones").document(_th(tok)).set({"uid": uid, "exp": time.time() + SESION_DIAS * 86400})

    def uid_de_sesion(self, tok):
        d = self.fs.collection("rumbo_sesiones").document(_th(tok)).get()
        x = d.to_dict() if d.exists else None
        return x["uid"] if x and x["exp"] > time.time() else None

    def borrar_sesion(self, tok):
        self.fs.collection("rumbo_sesiones").document(_th(tok)).delete()

    @classmethod
    def _partes(cls, valor: str) -> list[str]:
        """Codifica fragmentos binarios independientes para evitar UTF-8 partido."""
        raw = valor.encode("utf-8")
        return [base64.b64encode(raw[i:i + cls.TAM_PARTE]).decode("ascii")
                for i in range(0, len(raw), cls.TAM_PARTE)] or [""]

    @staticmethod
    def _unir_partes(partes: list[str]) -> str:
        return b"".join(base64.b64decode(p) for p in partes).decode("utf-8")

    def leer_datos(self, uid):
        root = self.fs.collection("rumbo_datos").document(uid)
        # La transacción garantiza que versión y fragmentos correspondan a la misma escritura.
        tx = self.fs.transaction()
        @self.firestore.transactional
        def leer(t):
            meta = root.get(transaction=t)
            if not meta.exists:
                return 0, {"c": []}
            info = meta.to_dict()
            refs = [root.collection("partes").document(f"{i:04d}") for i in range(info["partes"])]
            valores = []
            for ref in refs:
                snap = ref.get(transaction=t)
                if not snap.exists:
                    raise RuntimeError("La sincronización de tus datos está incompleta. Inténtalo de nuevo.")
                valores.append(snap.to_dict()["contenido"])
            return info["version"], _deserializar_datos(self._unir_partes(valores))
        return leer(tx)

    def escribir_datos(self, uid, base, datos):
        """Escritura atómica por usuario con control optimista de versión."""
        serializado = _serializar_datos(datos)
        partes = self._partes(serializado)
        root = self.fs.collection("rumbo_datos").document(uid)

        @self.firestore.transactional
        def tx(t):
            actual_doc = root.get(transaction=t)
            anterior = actual_doc.to_dict() if actual_doc.exists else None
            actual = anterior["version"] if anterior else 0
            if actual != base:
                if anterior:
                    refs = [root.collection("partes").document(f"{i:04d}")
                            for i in range(anterior["partes"])]
                    valores = []
                    for ref in refs:
                        snap = ref.get(transaction=t)
                        if not snap.exists:
                            raise RuntimeError("La sincronización de tus datos está incompleta. Inténtalo de nuevo.")
                        valores.append(snap.to_dict()["contenido"])
                    datos_actuales = _deserializar_datos(self._unir_partes(valores))
                else:
                    datos_actuales = {"c": []}
                raise Conflicto(actual, datos_actuales)

            partes_ref = root.collection("partes")
            for i, contenido in enumerate(partes):
                t.set(partes_ref.document(f"{i:04d}"), {"contenido": contenido})
            # Elimina fragmentos sobrantes si el nuevo contenido es más pequeño.
            if anterior:
                for i in range(len(partes), anterior.get("partes", 0)):
                    t.delete(partes_ref.document(f"{i:04d}"))
            t.set(root, {"version": actual + 1, "partes": len(partes), "mod": time.time()})
            return actual + 1
        return tx(self.fs.transaction())


def abrir():
    if os.getenv("STORE", "").lower() == "firestore":
        return Firestore()
    return Sqlite(os.getenv("RUMBO_DB", str(Path(__file__).resolve().parent.parent / "data" / "rumbo.db")))


# ---- reglas de negocio (sin FastAPI, fáciles de probar) ----
class ErrorUsuario(Exception):
    def __init__(self, codigo, texto):
        self.codigo, self.texto = codigo, texto


_fallos: dict[str, list[float]] = {}


def _limitar(correo):
    ahora = time.time()
    L = [t for t in _fallos.get(correo, []) if ahora - t < 300]
    _fallos[correo] = L
    if len(L) >= 6:
        raise ErrorUsuario(429, "Demasiados intentos. Espera unos minutos e inténtalo de nuevo.")


def limpiar_perfil(d: dict) -> dict:
    av = d.get("avatar") or {}
    av = {k: int(av.get(k, 0)) % 12 for k in ("piel", "peinado", "pelo", "ropa", "fondo")} | {
        "lentes": bool(av.get("lentes", True)), "barba": bool(av.get("barba", False))}
    return {"nombre": str(d.get("nombre", "")).strip()[:40], "universidad": str(d.get("universidad", "")).strip()[:60],
            "ciclo": str(d.get("ciclo", "")).strip()[:20], "avatar": av}


def registrar(db, d: dict):
    correo = str(d.get("correo", "")).strip().lower()
    clave = str(d.get("clave", ""))
    perfil = limpiar_perfil(d)
    if not perfil["nombre"]:
        raise ErrorUsuario(422, "Escribe tu nombre.")
    if not EMAIL_RE.match(correo) or len(correo) > 120:
        raise ErrorUsuario(422, "Escribe un correo válido.")
    if len(clave) < 6 or len(clave) > 100:
        raise ErrorUsuario(422, "La contraseña debe tener al menos 6 caracteres.")
    uid = secrets.token_hex(8)
    sal, h = hash_clave(clave)
    if not db.crear_usuario(uid, correo, sal, h, perfil):
        raise ErrorUsuario(409, "Ya existe una cuenta con ese correo. Inicia sesión.")
    return sesion(db, uid)


def entrar(db, correo, clave):
    correo = str(correo).strip().lower()
    _limitar(correo)
    u = db.usuario_por_correo(correo)
    if not u or not clave_ok(str(clave), u["sal"], u["hash"]):
        _fallos.setdefault(correo, []).append(time.time())
        raise ErrorUsuario(401, "Correo o contraseña incorrectos.")
    _fallos.pop(correo, None)
    return sesion(db, u["id"])


def sesion(db, uid):
    tok = secrets.token_urlsafe(32)
    db.crear_sesion(tok, uid)
    return {"token": tok, "usuario": publico(db.usuario(uid))}


def publico(u):
    return {"id": u["id"], "correo": u["correo"], **json.loads(u["perfil"])}
