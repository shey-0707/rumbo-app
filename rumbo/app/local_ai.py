"""Gemma remoto (OpenRouter, API compatible con OpenAI) o Ollama local.

En despliegues públicos configura OPENROUTER_API_KEY y, opcionalmente,
GEMMA_MODEL. Para desarrollo local se conserva Ollama con OLLAMA_URL y
OLLAMA_MODEL. Nunca se expone la clave al navegador.
"""
import base64
import io
import json
import os
import time
import urllib.error
import urllib.request

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma4:e2b")
# Alias de compatibilidad con el comprobador local de versiones anteriores.
MODELO = OLLAMA_MODEL
URL = OLLAMA_URL
OPENROUTER_URL = os.getenv("GEMMA_API_BASE", "https://openrouter.ai/api/v1").rstrip("/")
GEMMA_MODEL = os.getenv("GEMMA_MODEL", "google/gemma-4-26b-a4b-it:free")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
_cache = {"t": 0.0, "ok": False}


class SinIALocal(Exception):
    def __init__(self, mensaje, http=503, *, alcance="", espera=None):
        super().__init__(mensaje)
        self.http, self.alcance, self.espera = http, alcance, espera


def modelo_respaldo():
    """Respaldo gratuito explícito; jamás selecciona modelos de pago automáticamente."""
    modelo = os.getenv("OPENROUTER_FREE_FALLBACK", "").strip()
    if (modelo == "openrouter/free" or modelo.endswith(":free")) and modelo != GEMMA_MODEL:
        if OPENROUTER_URL == "https://openrouter.ai/api/v1":
            return modelo
    return ""


def _error_limite(exc, detalle):
    try:
        metadata = json.loads(detalle).get("error", {}).get("metadata", {}) or {}
        alcance = str(metadata.get("limit_source", ""))
    except (ValueError, AttributeError, TypeError):
        alcance = ""
    try:
        espera = float(exc.headers.get("Retry-After", ""))
    except (AttributeError, ValueError, TypeError):
        espera = None
    return SinIALocal("OpenRouter alcanzó un límite de solicitudes (HTTP 429). Consulta la cuota y vuelve a intentarlo cuando se restablezca.", 429, alcance=alcance, espera=espera)



def _ollama_disponible(forzar: bool = False) -> bool:
    if not forzar and time.time() - _cache["t"] < 30:
        return _cache["ok"]
    ok = False
    try:
        with urllib.request.urlopen(OLLAMA_URL + "/api/tags", timeout=1.5) as r:
            nombres = [m.get("name", "") for m in json.load(r).get("models", [])]
        base = OLLAMA_MODEL.split(":")[0]
        ok = any(n == OLLAMA_MODEL or (n.split(":")[0] == base and ":" not in OLLAMA_MODEL) for n in nombres)
    except Exception:  # noqa: BLE001
        ok = False
    _cache.update(t=time.time(), ok=ok)
    return ok


def disponible_local(forzar: bool = False) -> bool:
    """Indica si Ollama está disponible en esta misma máquina."""
    return _ollama_disponible(forzar)


def disponible_remota() -> bool:
    """Indica si se configuró un proveedor remoto; no garantiza su cuota/uptime."""
    return bool(OPENROUTER_KEY)


def disponible(forzar: bool = False) -> bool:
    return disponible_remota() or disponible_local(forzar)


def _texto_pdf(d: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise SinIALocal("Para leer PDFs instala pypdf.") from exc
    try:
        txt = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(d)).pages[:60])
    except Exception as exc:  # noqa: BLE001
        raise SinIALocal("No pude leer ese PDF.") from exc
    if len(txt.strip()) < 30:
        raise SinIALocal("Ese PDF parece escaneado. Súbelo como imagen o utiliza Gemini para procesarlo.")
    return txt[:40000]


def _preparar_contenidos(contents: list):
    textos, imagenes = [], []
    for c in contents:
        if isinstance(c, str):
            textos.append(c)
            continue
        d, mime = c
        if mime.startswith("image/"):
            imagenes.append((base64.b64encode(d).decode("ascii"), mime))
        elif mime == "application/pdf":
            textos.insert(0, "Contenido del documento:\n" + _texto_pdf(d))
        else:
            raise SinIALocal("Este tipo de archivo (audio o video) necesita Gemini.")
    return "\n\n".join(textos), imagenes


def _generar_openrouter(contents: list, schema: dict | None = None, modelo: str | None = None) -> str:
    texto, imagenes = _preparar_contenidos(contents)
    partes = [{"type": "text", "text": texto or "Responde a la solicitud."}]
    for b64, mime in imagenes:
        partes.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}})

    mensaje = {"role": "user", "content": partes if imagenes else texto}
    payload = {"model": modelo or GEMMA_MODEL, "messages": [mensaje], "stream": False, "temperature": 0.2}
    if schema:
        # Gemma 4 en OpenRouter admite modo JSON. Incluimos el esquema en el
        # mensaje porque el endpoint gratuito no garantiza validación estricta.
        mensaje["content"] = (texto + "\n\nResponde SOLO con un objeto JSON válido que cumpla este esquema:\n" +
                              json.dumps(schema, ensure_ascii=False)) if not imagenes else partes + [
                                  {"type": "text", "text": "Responde SOLO con un objeto JSON válido que cumpla este esquema: " + json.dumps(schema, ensure_ascii=False)}]
        payload["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        OPENROUTER_URL + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {OPENROUTER_KEY}", "Content-Type": "application/json",
                 "HTTP-Referer": os.getenv("PUBLIC_APP_URL", "https://rumbo.app"), "X-Title": "Rumbo"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.load(r)
        texto = data["choices"][0]["message"]["content"]
        if not isinstance(texto, str) or not texto.strip():
            raise SinIALocal("OpenRouter devolvió una respuesta vacía.", 502)
        return texto
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode(errors="ignore")
        if exc.code == 429:
            raise _error_limite(exc, detalle) from exc
        if exc.code in (401, 403):
            raise SinIALocal("OpenRouter rechazó la clave o los permisos. Revisa OPENROUTER_API_KEY.", exc.code) from exc
        raise SinIALocal(f"OpenRouter respondió HTTP {exc.code}.", exc.code) from exc
    except SinIALocal:
        raise
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise SinIALocal("El servicio remoto de Gemma devolvió una respuesta inesperada.") from exc
    except Exception as exc:  # noqa: BLE001
        raise SinIALocal("No se pudo conectar con el servicio remoto de Gemma.") from exc


def _generar_ollama(contents: list, schema: dict | None = None) -> str:
    textos, imagenes = [], []
    for c in contents:
        if isinstance(c, str):
            textos.append(c)
        else:
            d, mime = c
            if mime.startswith("image/"):
                imagenes.append(base64.b64encode(d).decode("ascii"))
            elif mime == "application/pdf":
                textos.insert(0, "Contenido del documento:\n" + _texto_pdf(d))
            else:
                raise SinIALocal("Sin conexión no puedo transcribir videos ni audios: eso necesita Gemini.")
    msg = {"role": "user", "content": "\n\n".join(textos)}
    if imagenes:
        msg["images"] = imagenes
    body = {"model": OLLAMA_MODEL, "messages": [msg], "stream": False}
    if schema:
        body["format"] = schema
    req = urllib.request.Request(OLLAMA_URL + "/api/chat", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.load(r)["message"]["content"]
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode(errors="ignore")[:200]
        if exc.code == 404:
            raise SinIALocal(f"Falta el modelo local. Ejecuta: ollama pull {OLLAMA_MODEL}") from exc
        raise SinIALocal(f"Gemma local falló: {detalle}") from exc
    except Exception as exc:  # noqa: BLE001
        raise SinIALocal("Gemma local no responde. Abre Ollama e inténtalo de nuevo.") from exc


def generar(contents: list, schema: dict | None = None) -> str:
    """Gemma remoto, respaldo gratuito opcional y Ollama si está disponible."""
    errores = []
    if OPENROUTER_KEY:
        try:
            return _generar_openrouter(contents, schema)
        except SinIALocal as exc:
            errores.append(exc)
            # Solo un reintento breve, cuando el proveedor indica cuándo hacerlo.
            if exc.http == 429 and exc.espera is not None and 0 < exc.espera <= 10:
                time.sleep(exc.espera)
                try:
                    return _generar_openrouter(contents, schema)
                except SinIALocal as segundo:
                    errores.append(segundo)
                    exc = segundo
            respaldo = modelo_respaldo()
            # No insistir con otro modelo si el límite afecta a toda la cuenta.
            general = (exc.alcance.startswith("openrouter_") or
                       exc.alcance in {"account", "key", "global"})
            if respaldo and exc.http in (429, 404, 502, 503, 504) and not general:
                try:
                    return _generar_openrouter(contents, schema, modelo=respaldo)
                except SinIALocal as otro:
                    errores.append(otro)
    if _ollama_disponible():
        try:
            return _generar_ollama(contents, schema)
        except SinIALocal as exc:
            errores.append(exc)
    if errores:
        mensajes = list(dict.fromkeys(str(e) for e in errores))
        codigo = 429 if any(e.http == 429 for e in errores) else errores[-1].http
        raise SinIALocal(" ".join(mensajes), codigo) from errores[-1]
    raise SinIALocal("Gemma no está configurado. En la nube configura OPENROUTER_API_KEY; en local, inicia Ollama y descarga el modelo.")
