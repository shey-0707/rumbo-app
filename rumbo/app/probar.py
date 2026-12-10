"""Prueba la conexión con Gemini:  python -m app.probar

Si no encuentra la API key, te la pide (sin mostrarla) y la guarda en el archivo .env
para que no tengas que escribirla otra vez en cada terminal.
"""
import os
import sys
from getpass import getpass

from . import ENV_PATH


def _guardar_key(key: str) -> None:
    lineas = []
    if ENV_PATH.is_file():
        lineas = [l for l in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
                  if not l.strip().startswith("GEMINI_API_KEY")]
    lineas.append(f"GEMINI_API_KEY={key}")
    ENV_PATH.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main() -> int:
    print("== Prueba de conexión de Rumbo con Gemini ==\n")
    if os.getenv("DEMO_MODE") == "1":
        print("⚠️  Tienes DEMO_MODE=1 en esta terminal: la app NO usará Gemini.")
        print("   Quítalo con:  Remove-Item Env:DEMO_MODE   (o abre una terminal nueva)\n")
        os.environ.pop("DEMO_MODE")

    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or os.getenv("GOOGLE_CLOUD_PROJECT")):
        print("No encontré tu API key. Sácala gratis en https://aistudio.google.com/apikey")
        key = getpass("Pégala aquí y pulsa Enter (no se verá mientras la pegas): ").strip()
        if not key:
            print("❌ No pegaste nada.")
            return 1
        os.environ["GEMINI_API_KEY"] = key
        _guardar_key(key)
        print(f"   Guardada en {ENV_PATH} (este archivo NO se sube a git).\n")

    try:
        import google.genai  # noqa: F401
    except ImportError:
        print("❌ Falta la librería de Gemini. Ejecuta:  pip install -r requirements.txt")
        return 1

    from . import gemini_client as gc

    origen = "API key de AI Studio" if gc.usa_api_key() else "Vertex AI (proyecto " + os.getenv("GOOGLE_CLOUD_PROJECT", "") + ")"
    print(f"Conexión: {origen}")
    print(f"Modelo:   {gc.MODEL}   (respaldo: {', '.join(gc.RESPALDO) or 'ninguno'})\n")

    try:
        t = gc._llamar(["Responde solo con la palabra: listo"])
        print(f"✅ 1/2 Gemini responde: {t.strip()[:60]}")
    except gc.ErrorGemini as e:
        print(f"❌ 1/2 {e}")
        return 1

    try:
        sim = gc.generar_simulacro("Cálculo II", ["Integrales indefinidas"], n=1)
        print(f"✅ 2/2 JSON estructurado OK. Pregunta de ejemplo: {sim.preguntas[0].enunciado[:90]}")
    except gc.ErrorGemini as e:
        print(f"❌ 2/2 {e}")
        return 1

    from . import local_ai

    if local_ai.disponible(forzar=True):
        print(f"✅ Extra: Gemma local ({local_ai.MODELO}) lista. Rumbo la usará si no hay internet.")
    else:
        print(f"ℹ️  Extra: Gemma local no está instalada. Para usar la IA sin internet: instala Ollama y ejecuta  ollama pull {local_ai.MODELO}")

    print("\nTodo listo. Arranca la app con:  uvicorn app.main:app --port 8080")
    print("En la pestaña del silabo debe aparecer «✨ Gemini conectado» en vez de «Modo demo».")
    return 0


if __name__ == "__main__":
    sys.exit(main())
