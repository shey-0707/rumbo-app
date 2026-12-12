# Rumbo — del silabo a tu plan de estudio

Sube el silabo (PDF o foto). Gemini extrae evaluaciones, fechas, pesos y temario; tú lo revisas; la app arma un plan diario con estudio, repasos espaciados y un simulacro el día previo a cada examen.

## Probar en local (sin credenciales)

```bash
pip install -r requirements.txt
DEMO_MODE=1 uvicorn app.main:app --reload --port 8080
# abre http://localhost:8080 y pulsa "Probar con un ejemplo"
python -m pytest        # tests del planificador (pip install pytest)
```

Si no hay `GEMINI_API_KEY` ni `GOOGLE_CLOUD_PROJECT`, la app arranca sola en modo demo (aparece una etiqueta arriba).

## Con Gemini real (gratis, sin facturación)

1. Saca una API key en https://aistudio.google.com/apikey («Create API key in new project»).
2. `python -m app.probar` → te pide la key, la guarda en `.env` (ignorado por git) y prueba la conexión.
3. `uvicorn app.main:app --port 8080` → en la pestaña del silabo verás «✨ Gemini conectado».

- Modelo por defecto: `gemini-3.5-flash-lite` (el que más cuota gratuita tiene). Respaldo automático si se agota la cuota: `GEMINI_RESPALDO` (por defecto `gemini-3.1-flash-lite,gemini-3.6-flash`).
- Los botones «Probar con ejemplo» no llaman a Gemini: no gastan cuota y sirven de plan B en la demo.
- Archivos grandes (más de 15 MB en total) se suben con la Files API, que es gratis.
- En el plan gratuito Google puede usar lo que envías para mejorar sus productos: no subas datos sensibles.
- Vertex AI (`GOOGLE_CLOUD_PROJECT`) requiere facturación; para no gastar, usa la API key.

## Gemma remoto para despliegues públicos (OpenRouter)

- Para que todas las personas que abran Rumbo puedan utilizar Gemma, el backend puede conectarse a un proveedor remoto compatible con OpenAI. La clave se guarda exclusivamente en el servidor como `OPENROUTER_API_KEY`; nunca en `index.html`, JavaScript ni Git.
- Variables: `OPENROUTER_API_KEY`, `GEMMA_MODEL` (por defecto `google/gemma-4-26b-a4b-it:free`), `GEMMA_API_BASE` (por defecto `https://openrouter.ai/api/v1`) y opcionalmente `PUBLIC_APP_URL`.
- Gemma remoto admite texto, imágenes y PDFs con texto extraíble. El procesamiento de audio/video continúa usando Gemini. La disponibilidad, los límites y la cuota dependen del modelo y del proveedor; una variante gratuita puede limitar o rechazar solicitudes.
- En desarrollo local se conserva Ollama mediante `OLLAMA_URL` y `OLLAMA_MODEL`. Si no hay clave remota, Rumbo puede seguir usando Ollama local.
- `IA_LOCAL=auto` permite usar Gemma como respaldo de Gemini; `siempre` utiliza Gemma; `no` desactiva Gemma.

## Persistencia en Firestore para despliegues

- Instala las dependencias de `requirements.txt`, incluida `google-cloud-firestore`.
- Configura `STORE=firestore` y `GOOGLE_CLOUD_PROJECT`.
- Fuera de Google Cloud, proporciona la cuenta de servicio en `FIREBASE_SERVICE_ACCOUNT_JSON` como JSON en una variable secreta del hosting. En Google Cloud se pueden usar las credenciales predeterminadas del servicio.
- No subas el JSON de la cuenta de servicio al repositorio. Otorga a esa cuenta únicamente los permisos necesarios para acceder a Firestore.
- `REQUIRE_AUTH=1` exige iniciar sesión antes de utilizar los endpoints de IA.

## Desplegar en Cloud Run

```bash
PROJECT=tu-proyecto-gcp
gcloud config set project $PROJECT
gcloud services enable run.googleapis.com aiplatform.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com

gcloud run deploy rumbo --source . --region us-central1 --allow-unauthenticated \
  --max-instances 3 \
  --set-env-vars GOOGLE_CLOUD_PROJECT=$PROJECT,GOOGLE_CLOUD_LOCATION=us-central1

# La cuenta de servicio de Cloud Run necesita permiso para llamar a Gemini:
SA=$(gcloud run services describe rumbo --region us-central1 --format='value(spec.template.spec.serviceAccountName)')
gcloud projects add-iam-policy-binding $PROJECT --member="serviceAccount:$SA" --role="roles/aiplatform.user"
```

Ojo: con `--allow-unauthenticated` cualquiera con el enlace puede gastar tu cuota de Gemini. Para el hackathon déjalo con `--max-instances` bajo y, pasada la demo, elimina el servicio o quita el acceso público.

## Estructura

```
app/main.py           API (FastAPI) + sirve el frontend
app/gemini_client.py  funciones de Gemini: silabo, mapa de conocimiento, TeachBack y práctica
app/planner.py        planificador determinista (sin IA): estudio, repasos a 1/3/7 días, simulacro
app/models.py         esquemas (también son el response_schema de Gemini)
app/static/index.html interfaz de 3 pasos
tests/                tests del planificador
```

## NeuroLearn + TeachBack AI

- **Mapa de conocimiento:** en cada curso, abre «Mapa + enseñar» y genera un grafo a partir de tus apuntes y temas del silabo. Los nodos son conceptos; las flechas muestran prerrequisitos. Selecciona un nodo para revisar su explicación y llevarlo directamente a TeachBack.
- **TeachBack AI:** escribe una explicación como si enseñaras a alguien que recién empieza. Gemini responde como estudiante, hace una pregunta de seguimiento, estima el nivel de comprensión, señala vacíos y propone un reto de aplicación.
- **Relación entre ambas:** usa los conceptos del mapa como temas de TeachBack. Si una explicación deja vacíos, vuelve al nodo correspondiente y refuerza sus prerrequisitos.
- En modo demo hay un mapa ilustrativo de estadística y respuestas de ejemplo. Con Gemini conectado, el mapa se genera a partir del material del curso.


## Cuentas y sincronización entre dispositivos

- Registro e inicio de sesión con correo y contraseña (la contraseña se guarda con PBKDF2 y sal; la sesión dura 90 días). El usuario elige nombre, universidad, ciclo y un avatar personalizable.
- Los cursos, apuntes, notas y feedback se guardan en el servidor por cuenta y se sincronizan solos (1,5 s después de cada cambio). Si dos dispositivos editan a la vez, se fusionan curso por curso (gana el cambio más reciente) y los cursos borrados no reaparecen.
- Sin cuenta se puede usar como invitado (datos solo en el navegador). Al crear la cuenta, los cursos del invitado, incluidos los de la v9, se pasan a la nube.
- Almacenamiento:
  - **Local (por defecto):** SQLite en `data/rumbo.db`, sin configurar nada.
  - **Despliegue en la nube:** utiliza Firestore (`STORE=firestore`, `GOOGLE_CLOUD_PROJECT` y credenciales privadas de servidor). La integración debe probarse con un proyecto real antes de publicar.
- `REQUIRE_AUTH=1` obliga a tener sesión para usar los endpoints con Gemini, así nadie sin cuenta gasta tu cuota. Úsalo al desplegar.
- Límite de datos enviados por cuenta: 8 MB. La autenticación (registro e inicio de sesión) no ocupa 8 MB: ese límite corresponde al conjunto de cursos, apuntes, transcripciones y progreso que se sincroniza. En SQLite y Firestore los datos se guardan con compresión zlib transparente cuando conviene; los registros antiguos sin comprimir siguen siendo compatibles.

### Nubi: historial y sincronización (v26)
El historial de Pregunta se guarda por curso en los datos de la cuenta. Nuevo chat abre una conversación vacía sin borrar las anteriores. El historial se puede reabrir desde la lista lateral. Con sesión iniciada se sincroniza por `/api/datos`; como invitado permanece en el navegador. El botón Sincronizar intenta recuperar y guardar cambios pendientes. El límite existente de 8 MB por cuenta incluye el historial. Las conversaciones de v25 que solo existían en memoria no se pueden recuperar desde el servidor.
