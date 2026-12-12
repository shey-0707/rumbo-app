from datetime import date
from pathlib import Path

import json
import os
import logging

from fastapi import APIRouter, Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from typing import Literal

from . import gemini_client as gc
from . import store as st
from .models import CursoIn
from .planner import generar_plan, parse_fecha

app = FastAPI(title="Rumbo", description="Del silabo a un plan de estudio")
DB = st.abrir()
# En producción pon REQUIRE_AUTH=1: solo usuarios con sesión podrán gastar cuota de Gemini.
REQUIRE_AUTH = os.getenv("REQUIRE_AUTH", "").lower() in ("1", "true", "si")


def _token(authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


def usuario_actual(authorization: str | None = Header(None)) -> str:
    t = _token(authorization)
    uid = DB.uid_de_sesion(t) if t else None
    if not uid:
        raise HTTPException(401, "Inicia sesión para continuar.")
    return uid


def guard(authorization: str | None = Header(None)):
    if REQUIRE_AUTH:
        usuario_actual(authorization)


def _falla(texto: str, exc: Exception) -> HTTPException:
    e = gc.traducir(exc)
    return HTTPException(e.http, f"{texto}. {e}")


ai = APIRouter(dependencies=[Depends(guard)])  # todos los endpoints que usan Gemini

MAX_BYTES = 15 * 1024 * 1024
MIMES = {"application/pdf", "image/png", "image/jpeg", "image/webp", "video/mp4", "video/webm", "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav", "audio/wave", "audio/webm", "audio/mp4", "audio/ogg"}


@app.get("/api/health")
def health():
    from . import local_ai
    return {"ok": True, "modo_demo": gc.modo_demo(), "modelo": None if gc.modo_demo() else gc.MODEL,
            "ia_local": gc.IA_LOCAL != "no" and local_ai.disponible_local(),
            "modelo_local": local_ai.OLLAMA_MODEL,
            "gemma_remota": gc.IA_LOCAL != "no" and local_ai.disponible_remota(),
            "modelo_gemma": local_ai.GEMMA_MODEL,
            "requiere_cuenta": REQUIRE_AUTH}


@ai.post("/api/silabo")
async def api_silabo(archivo: UploadFile = File(...)):
    if archivo.content_type not in MIMES:
        raise HTTPException(415, "Sube un PDF o una imagen (PNG, JPG, WEBP).")
    data = await archivo.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "El archivo supera los 15 MB.")
    try:
        return gc.extraer_silabo(data, archivo.content_type)
    except Exception as exc:  # error de Gemini/credenciales: no tumbar la app
        raise _falla("No se pudo leer el silabo", exc) from exc


@ai.post("/api/plan")
def api_plan(curso: CursoIn):
    hoy = parse_fecha(curso.hoy) or date.today()
    return generar_plan(curso.silabo, hoy, curso.horas_por_dia, curso.dificultad)


class SimulacroIn(BaseModel):
    curso: str
    temas: list[str] = []
    n: int = 5
    estilo: str = ""


@ai.post("/api/simulacro")
def api_simulacro(body: SimulacroIn):
    try:
        return gc.generar_simulacro(body.curso, body.temas, max(1, min(body.n, 40)), body.estilo)
    except Exception as exc:
        raise _falla("No se pudo generar el simulacro", exc) from exc


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=1500)


class ChatIn(BaseModel):
    curso: str
    contexto: str = ""
    pregunta: str
    historial: list[ChatTurn] = Field(default_factory=list, max_length=6)


@ai.post("/api/chat")
def api_chat(b: ChatIn):
    try:
        return {"respuesta": gc.responder(b.curso, b.contexto, b.pregunta[:1000], [t.model_dump() for t in b.historial])}
    except Exception as exc:
        raise _falla("No se pudo responder", exc) from exc


class MapaIn(BaseModel):
    curso: str
    contexto: str = ""
    temas: list[str] = []
    mapa: gc.MapaConocimiento | None = None
    nodo_id: str | None = None

@ai.post("/api/mapa-conocimiento")
def api_mapa(b: MapaIn):
    try:
        if b.mapa is not None and b.nodo_id:
            return gc.ampliar_rama_conocimiento(b.curso, b.contexto, b.temas, b.mapa, b.nodo_id)
        return gc.generar_mapa_conocimiento(b.curso, b.contexto, b.temas)
    except Exception as exc:
        raise _falla("No se pudo construir el mapa", exc) from exc

class TeachBackIn(BaseModel):
    curso: str
    tema: str
    contexto: str = ""
    historial: list[dict] = []
    explicacion: str

@ai.post("/api/teachback")
def api_teachback(b: TeachBackIn):
    try:
        return gc.teachback_turno(b.curso, b.tema, b.contexto, b.historial, b.explicacion)
    except Exception as exc:
        raise _falla("No se pudo evaluar tu explicación", exc) from exc


class EjIn(BaseModel):
    curso: str
    modalidad: str = "escrito"
    temas: list[str] = []
    n: int = 3
    contexto: str = ""


@ai.post("/api/ejercicios")
def api_ejercicios(b: EjIn):
    try:
        return gc.generar_ejercicios(b.curso, b.temas, max(1, min(b.n, 10)), b.contexto, b.modalidad)
    except Exception as exc:
        raise _falla("No se pudieron generar ejercicios", exc) from exc


@ai.post("/api/revisar")
async def api_revisar(archivos: list[UploadFile] = File(...), enunciado: str = Form(""), metodo_esperado: str = Form(""),
                      solucion_modelo: str = Form(""), contexto: str = Form("")):
    fs = await _leer(archivos)
    try:
        return gc.revisar_solucion(fs, enunciado, metodo_esperado, solucion_modelo, contexto)
    except Exception as exc:
        raise _falla("No se pudo revisar", exc) from exc


@ai.post("/api/feedback")
async def api_feedback(archivos: list[UploadFile] = File(...), consigna: str = Form(""), rubricas: list[UploadFile] = File(default=[])):
    fs = await _leer(archivos)
    try:
        return await run_in_threadpool(gc.dar_feedback, fs, consigna, await _leer(rubricas))
    except Exception as exc:
        raise _falla("No se pudo dar feedback", exc) from exc


async def _leer(archivos: list[UploadFile]):
    out = []
    if len(archivos) > 6:
        raise HTTPException(400, "Máximo 6 archivos por apartado.")
    for a in archivos:
        if a.content_type not in MIMES:
            raise HTTPException(415, "Sube PDF o imágenes.")
        d = await a.read()
        if len(d) > MAX_BYTES:
            raise HTTPException(413, "Un archivo supera los 15 MB.")
        out.append((d, a.content_type))
    return out


@ai.post("/api/apuntes")
async def api_apuntes(archivos: list[UploadFile] = File(default=[]), temas: str = Form(""), previos: str = Form("")):
    if not archivos:
        try:
            notas = json.loads(previos)
            if not isinstance(notas, list) or not notas:
                raise ValueError()
            for nota in notas:
                gc.ApunteTema.model_validate(nota)
        except (ValueError, TypeError):
            raise HTTPException(400, "Sube material o selecciona apuntes existentes para mejorar.")
    fs = await _leer(archivos)
    try:
        return await run_in_threadpool(gc.generar_apuntes, fs, [t for t in temas.split("|") if t], previos)
    except Exception as exc:
        raise _falla("No se pudieron generar los apuntes", exc) from exc


@ai.post("/api/examenes")
async def api_examenes(archivos: list[UploadFile] = File(...), temas: str = Form("")):
    fs = await _leer(archivos)
    try:
        return gc.analizar_examenes(fs, [t for t in temas.split("|") if t])
    except Exception as exc:
        raise _falla("No se pudo analizar", exc) from exc


@ai.post("/api/oral")
async def api_oral(pregunta: str = Form(...), contexto: str = Form(""), respuesta: str = Form(""), archivos: list[UploadFile] = File(default=[])):
    if not archivos and not respuesta.strip():
        raise HTTPException(400, "Sube una grabación o escribe una respuesta.")
    fs = await _leer(archivos)
    try:
        return await run_in_threadpool(gc.revisar_oral, fs, pregunta, contexto, respuesta)
    except Exception as exc:
        raise _falla("No se pudo evaluar la respuesta oral", exc) from exc


@ai.post("/api/sustentacion")
async def api_sustentacion(trabajo: list[UploadFile] = File(...),
                           rubricas: list[UploadFile] = File(default=[]),
                           audio: list[UploadFile] = File(default=[]),
                           parte: str = Form(...), consigna: str = Form(""),
                           historial: str = Form("[]"), respuesta: str = Form("")):
    if not parte.strip() or len(parte) > 2000:
        raise HTTPException(400, "Indica la parte que expondrás (máximo 2000 caracteres).")
    if len(consigna) > 5000 or len(respuesta) > 12000 or len(historial) > 30000:
        raise HTTPException(400, "El texto o historial supera el límite permitido.")
    if not trabajo or (not audio and not respuesta.strip()) or len(audio) > 1:
        raise HTTPException(400, "Adjunta el trabajo y una grabación o respuesta escrita.")
    doc_mimes = {"application/pdf", "image/png", "image/jpeg", "image/webp"}
    if any(a.content_type not in doc_mimes for a in trabajo + rubricas):
        raise HTTPException(415, "El trabajo y la rúbrica deben ser PDF o imágenes.")
    if any(not (a.content_type or "").startswith("audio/") for a in audio):
        raise HTTPException(415, "Adjunta un archivo de audio compatible.")
    try:
        prev = json.loads(historial)
        if not isinstance(prev, list) or len(prev) > 8 or any(
            not isinstance(t, dict) or set(t) != {"pregunta", "respuesta", "feedback"}
            or any(not isinstance(v, str) or len(v) > 4000 for v in t.values()) for t in prev
        ):
            raise ValueError()
    except (ValueError, TypeError):
        raise HTTPException(400, "Historial de sustentación inválido.")
    fs, rs, au = await _leer(trabajo), await _leer(rubricas), await _leer(audio)
    if any(not data for data, _ in fs + rs + au):
        raise HTTPException(400, "Hay un archivo vacío.")
    try:
        return await run_in_threadpool(gc.revisar_sustentacion, fs, rs, au, parte.strip(), consigna, prev, respuesta)
    except Exception as exc:
        raise _falla("No se pudo analizar la sustentación", exc) from exc


# ---------- Cuentas y sincronización ----------
def _err(e: st.ErrorUsuario):
    return HTTPException(e.codigo, e.texto)


@app.post("/api/auth/registro")
def auth_registro(d: dict):
    try:
        r = st.registrar(DB, d)
    except st.ErrorUsuario as e:
        raise _err(e) from e
    datos = d.get("datos")  # datos locales que el visitante ya tenía como invitado
    if isinstance(datos, dict) and datos.get("c"):
        try:
            DB.escribir_datos(r["usuario"]["id"], 0, datos)
        except Exception:
            pass
    return r


@app.post("/api/auth/login")
def auth_login(d: dict):
    try:
        return st.entrar(DB, d.get("correo", ""), d.get("clave", ""))
    except st.ErrorUsuario as e:
        raise _err(e) from e


@app.post("/api/auth/logout")
def auth_logout(authorization: str | None = Header(None)):
    t = _token(authorization)
    if t:
        DB.borrar_sesion(t)
    return {"ok": True}


@app.get("/api/me")
def me(uid: str = Depends(usuario_actual)):
    return st.publico(DB.usuario(uid))


@app.put("/api/me")
def me_editar(d: dict, uid: str = Depends(usuario_actual)):
    u = DB.usuario(uid)
    DB.guardar_perfil(uid, st.limpiar_perfil({**json.loads(u["perfil"]), **d}))
    return st.publico(DB.usuario(uid))


def _error_sync(operacion, exc):
    # No enviar datos, credenciales ni trazas de excepciones al navegador.
    tipo = type(exc).__name__
    logging.getLogger("uvicorn.error").error("Sincronización %s: %s", operacion, tipo)
    if tipo in {"PermissionDenied", "Forbidden", "Unauthenticated", "DefaultCredentialsError", "RefreshError"}:
        return HTTPException(503, "Firestore: revisa los permisos o credenciales del servidor.")
    if tipo in {"ResourceExhausted", "TooManyRequests"}:
        return HTTPException(503, "Firestore: cuota o límite de solicitudes alcanzado.")
    if tipo in {"DeadlineExceeded", "ServiceUnavailable", "Aborted"}:
        return HTTPException(503, "Firestore: servicio temporalmente no disponible. Reintenta.")
    return HTTPException(500, f"No se pudo {operacion} los datos en el servidor ({tipo}).")


@app.get("/api/datos")
def datos_leer(uid: str = Depends(usuario_actual)):
    try:
        v, d = DB.leer_datos(uid)
    except Exception as exc:
        raise _error_sync("leer", exc) from exc
    return {"version": v, "datos": d}


@app.put("/api/datos")
async def datos_guardar(request: Request, uid: str = Depends(usuario_actual)):
    raw = await request.body()
    if request.headers.get("content-encoding", "").lower() == "gzip":
        import gzip
        try:
            raw = gzip.decompress(raw)
        except OSError as exc:
            raise HTTPException(400, "El paquete comprimido está dañado.") from exc
    if len(raw) > st.MAX_DATOS:
        raise HTTPException(413, "Tus datos sin comprimir superan 8 MB. Elimina apuntes o transcripciones largas.")
    try:
        body = json.loads(raw)
        base, datos = int(body["base"]), body["datos"]
        assert isinstance(datos, dict)
    except Exception:
        raise HTTPException(422, "Formato inválido.")
    try:
        return {"version": await run_in_threadpool(DB.escribir_datos, uid, base, datos)}
    except st.Conflicto as c:
        return JSONResponse({"conflicto": True, "version": c.version, "datos": c.datos}, status_code=409)
    except Exception as exc:
        raise _error_sync("guardar", exc) from exc


app.include_router(ai)
app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="static")
