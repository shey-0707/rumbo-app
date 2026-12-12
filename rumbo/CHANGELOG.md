## v38 — Portadas fotográficas por asignatura
- 16 imágenes temáticas generadas de estilo fotográfico, almacenadas como WebP local. Selección automática por nombre del curso; materias de la misma categoría pueden compartir portada.
- Portadas de proporción 2:1, sin iconos ni texto superpuesto, incluidas en la caché offline. No requiere API de imágenes ni modifica datos, backend o funcionalidades.
- Se adapta la prueba de portadas al nuevo formato.

## v37 — Portadas ilustradas de cursos
- Portadas SVG locales según el nombre de la materia, con ilustraciones temáticas y variaciones estables.
- Se elimina el rótulo Mi curso y se conserva el nombre, estado, botones y datos. Las portadas no requieren IA remota ni conexión tras almacenar la app.
- Se mantiene el diseño adaptable y toda la lógica de v36.

## v36 — Rediseño visual adaptable
- Nueva capa CSS, tarjetas de cursos, navegación por cuadrícula y Nubi en Inicio.
- Diseño adaptable con rejillas y controles para celular, tablet y laptop; desplazamiento interno del calendario y los mapas.
- Se preservan los manejadores de eventos, datos, API, proveedores, Firestore y funciones de v35. Caché actualizada.

## v30 — Identidades separadas y modo sin conexión
- Nubi recupera su avatar de conejo, independiente de la brújula de Rumbo.
- El avatar se incluye en la caché offline.
- Mensaje de modo sin conexión más preciso y protección del borrador de Nubi cuando el navegador está offline.
- Se conserva el historial y la sincronización de v29.

## v26 — Historial de Nubi y brújula
- Conversaciones guardadas por curso, con nuevo chat no destructivo y sincronización usando /api/datos.
- Fusión de conversaciones por ID y mensajes por ID ante conflictos.
- Estado de guardado y botón de sincronización en Pregunta.
- Logo de brújula y paleta azul petróleo; se conserva Nubi como asistente sin mascota de conejo.

# Historial de cambios de Rumbo

## v25 — Nubi, chatbot educativo

- Identidad de la mascota Nubi en Pregunta, con avatar, respuestas de IA, preguntas sugeridas y nuevo chat.
- Indicador circular integrado en el chat; conversaciones separadas por curso durante la sesión, con hasta seis mensajes recientes de contexto.
- Conserva la configuración de proveedores y Firestore. Las conversaciones no se guardan en la nube.
- Caché actualizada a v25.

## v23 — NeuroLearn: constelaciones

- Ramas distribuidas como grupos de estrellas independientes, con espacio entre grupos.
- Fondo espacial sutil, estrellas luminosas y conexiones académicas celestes.
- Etiquetas sin rectángulos, progresivas según el zoom, con comprobación de colisiones en pantalla y prioridad para las ramas principales y el concepto seleccionado.
- Zoom centrado en el cursor; resaltado de la rama seleccionada.
- Los mapas y niveles de dominio existentes siguen siendo compatibles: no se requiere regenerar ni cambiar proveedores de IA.
- Caché actualizada a v23.
- Se excluyen bases de datos locales, archivos temporales y cachés del paquete de distribución.

---

# CAMBIOS V22

- NeuroLearn: mayor separación entre ramas y niveles.
- Etiquetas desplazadas radialmente para evitar superposición.
- Texto inicial más pequeño y legible al hacer zoom.
- Cache del service worker actualizada a v22.

---

# Rumbo v21 — NeuroLearn detallado

Basado en v20. Se conserva el indicador de carga circular único y las integraciones de IA y almacenamiento.

- Construir mapa detallado: solicita a la IA entre 40 y 80 conceptos si el material lo permite, hasta 100 como objetivo máximo de la generación inicial, con 3 a 5 niveles cuando sean pertinentes. No se fuerza el número de conceptos ni se inventan temas para completar una cuota.
- Ampliar subconceptos: desde el panel de un concepto, solicita hasta 20 nuevos nodos por llamada (límite de ampliación acumulada de 160). Conserva los nodos y conexiones anteriores, elimina duplicados exactos normalizados y evita ciclos nuevos. Disponible con mapa real, no de demostración.
- Enfocar concepto: centra y amplía el concepto seleccionado. Se ajusta el tamaño de los nodos al espacio del grafo y se mantiene la vista general, zoom, búsqueda y dominio de TeachBack.
- La generación inicial usa el temario y los apuntes almacenados (hasta 48 000 caracteres de contexto); no vuelve a leer automáticamente los PDF originales. Una reconstrucción reemplaza el mapa anterior; la ampliación por rama lo conserva. El dominio se almacena por nombre de concepto.
- Una solicitud de IA por ampliación, sujeta a las cuotas de los proveedores. Si falla, se mantiene el mapa guardado.
- No hay cambios en las variables de entorno. Subir el contenido de `rumbo/` dentro de `rumbo-app/rumbo/` y desplegar en el servicio existente. El ZIP no contiene la base local ni credenciales.

Validación: 35 pruebas Python, 3 pruebas JS de lotes, pruebas JS de grafo (incluido mapa sintético de 128 nodos), sintaxis JS. No se verificó en navegador ni con credenciales de producción.

---

# Rumbo v20 — Indicador de carga único

- Se conserva solamente el indicador circular animado. Se eliminan las barras horizontales y sus referencias de JavaScript.
- El avance real por lotes y el tiempo transcurrido siguen visibles como texto. No se simula un porcentaje del proveedor.
- Se conserva NeuroLearn de v19 y toda la lógica de IA y almacenamiento.
- Caché PWA actualizada a v20.

Actualizar `app/static/index.html` y `app/static/sw.js` dentro de la carpeta `rumbo/` de GitHub, o subir el proyecto completo.

---

# Rumbo v19 — NeuroLearn y estado de actividad

Base: Rumbo v18. No se cambian las credenciales, proveedores, rutas de despliegue ni esquema de Firestore.

## Cambios
- Indicador de actividad continuo (spinner + barra animada), texto del lote y contador de tiempo transcurrido. La barra determinada representa exclusivamente lotes completados. No hay estimación ficticia del porcentaje de análisis del proveedor.
- NeuroLearn: fondo oscuro, nodos luminosos, líneas de contraste alto, raíz del curso, ramas y subconceptos. La jerarquía usa `padre_id` cuando existe; los mapas antiguos se adaptan con las conexiones disponibles, evitando ciclos. Las conexiones adicionales están diferenciadas mediante líneas discontinuas. El vínculo con la raíz es organizativo, no un prerrequisito académico.
- Buscador, zoom, desplazamiento, vista ampliada, panel de conceptos relacionados y sugerencia de siguiente tema.
- El dominio estimado se almacena por concepto y curso (`neuroDominio`) con fecha y vacíos de comprensión, a partir de la última evaluación real de TeachBack: sin evaluar, necesita refuerzo (0–59), en proceso (60–79), dominado (80–100). Los umbrales son una decisión de diseño, no una certificación; no se asigna dominio por subir archivos. El modo demo no modifica el dominio.
- La caché de la PWA se actualiza a v19. Los mapas existentes se visualizan sin volver a generarlos; para extraer nuevas subdivisiones, reconstruye el mapa con el botón correspondiente.

## Actualización
Subir el contenido a la carpeta `rumbo/` existente en GitHub; Render desplegará automáticamente. Conservar todas las variables de entorno, incluidos IA_LOCAL y OPENROUTER_FREE_FALLBACK. No borrar datos del curso.

## Pruebas locales
`python -m pytest -q`, `node tests/test_lotes_v17.cjs`, `node tests/test_neuro_v19.cjs`. Validación de sintaxis y compilación. La navegación local en Chromium está bloqueada por el entorno; faltan pruebas visuales e integraciones reales de IA y Firestore en producción.

---

# Rumbo v18 — disponibilidad de IA

- Conserva Gemini directo, Gemma mediante OpenRouter y Ollama. En `IA_LOCAL=auto` conserva el diagnóstico de Gemini incluso cuando falla la alternativa.
- OpenRouter devuelve HTTP 429 a la aplicación cuando se agota su capacidad. Se respeta `Retry-After` cuando indica una espera breve (máximo 10 segundos y un reintento). No se insiste con otro modelo si el proveedor identifica un límite general de OpenRouter.
- Respaldo gratuito opcional: `OPENROUTER_FREE_FALLBACK=openrouter/free`. Permite que OpenRouter seleccione otro modelo gratuito compatible; puede implicar otro proveedor subyacente y otra calidad de respuesta. No activa modelos de pago. No es una garantía de cuota ni una manera de superar límites de cuenta. Por defecto está desactivado; se activa explícitamente en Environment de Render si se acepta el cambio de modelo.
- No se modifican Firestore, usuarios, cursos, ni el procesamiento por lotes de v17. No se generan apuntes falsos cuando la IA falla.

## Render
Conservar el servicio y credenciales. `IA_LOCAL=auto` permite Gemini primero, alternativa si no está disponible. Revisar las cuotas en https://aistudio.google.com/rate-limit y https://openrouter.ai/settings/keys. No compartir las claves. Si ambos servicios alcanzan sus límites, volver a probar después de su restablecimiento.

## Verificación
Pruebas locales con respuestas simuladas; no se accedió a credenciales ni se verificó la cuota de producción.

---

# Rumbo v17 — corrección de apuntes

- Selección de más de seis archivos en Material de clase y Mis apuntes. El navegador envía lotes secuenciales de hasta seis archivos y hasta 30 MiB, manteniendo 15 MiB por archivo.
- Cada lote exitoso se guarda antes de iniciar el siguiente; si alguno falla, se informa cuántos terminaron. Volver a seleccionar únicamente los pendientes. La sincronización sigue usando el almacenamiento existente.
- Barra de avance basada en lotes completados, no en un porcentaje interno de la IA.
- Botón «Mejorar apuntes de esta semana» usa el texto guardado, sin exigir archivos; no recupera contenido del archivo original que no esté en el texto guardado.
- Se eliminan viñetas vacías; si la IA no proporciona preguntas, se generan dos preguntas generales de práctica basadas en el nombre del tema. Los apuntes antiguos no se modifican hasta solicitar mejora.
- El ejemplo de demostración ya no reemplaza apuntes guardados. Los temas pendientes aparecen en un bloque desplegable.
- Actualización del identificador de caché PWA a v17.

Verificación local: `DEMO_MODE=1 STORE=sqlite REQUIRE_AUTH=0 python -m pytest -q`; `node tests/test_lotes_v17.cjs`. No se comprobó la generación con credenciales reales ni el flujo completo en navegador/Render.

Para actualizar GitHub: abrir la carpeta `rumbo` existente y subir el contenido de `rumbo` del ZIP. No modificar las variables de entorno ni borrar datos existentes.

---

# Rumbo v16 — mejoras de experiencia y estudio

Base: Rumbo_v15_Firestore_corregido. Se conserva la arquitectura y las configuraciones de Gemini, OpenRouter/Gemma, Ollama, Firestore y Render.

- Inicio: vista del curso real y de su próxima sesión, estado vacío para usuarios nuevos, un solo botón de creación de plan. Onboarding e iconos vectoriales locales.
- Sílabo: agregar, modificar y eliminar evaluaciones, fechas, pesos, temas y modalidad. Tras corregir una evaluación, pulsa Generar mi plan para recalcular el calendario.
- Calendario mensual: sesiones editables, creación, eliminación y reprogramación. Se guarda en los datos de cada curso y usa el mecanismo de sincronización existente.
- Apuntes: resumen, utilidad, fórmulas cuando corresponda, ejemplo y preguntas. Mis apuntes por semana combina el material subido con el contenido previo. Se conserva el contenido combinado y los nombres de los archivos, no los archivos originales.
- NeuroLearn: grafo SVG oscuro, conexiones reales devueltas por la IA, distribución por fuerzas, búsqueda, zoom, desplazamiento, selección y panel de detalle. Se guarda por curso y enlaza con TeachBack.
- Exámenes: escritos de alternativas/desarrollo y oral mediante carga de audio o transcripción. La transcripción evalúa el contenido, no la expresión oral; los proveedores que no admitan audio pueden requerir Gemini. El examen oral admite hasta 10 preguntas por generación.
- Trabajos: carga separada de trabajo y rúbrica, instrucciones adicionales, feedback con deduplicación exacta y revisión reemplazada cuando se vuelve a cargar el mismo conjunto de archivos. Revisiones antiguas sin identificador de archivo pueden eliminarse manualmente; no se eliminan automáticamente las evaluaciones distintas.
- Estado del sistema: indicador indeterminado durante solicitudes, sin porcentajes ficticios.

## Verificación

21 pruebas automatizadas aprobadas en modo demo (19 originales y 2 nuevas), comprobación de sintaxis de JavaScript con Node y compilación de Python. No se pudo completar la prueba visual interactiva de Chromium porque el entorno bloqueó la navegación local. No se verificaron llamadas reales a servicios externos ni despliegue, por falta de credenciales/configuración de producción. No se incluyen bases de datos ni claves privadas.

## Ejecutar

Con las dependencias instaladas (`pip install -r requirements.txt`), iniciar `python -m uvicorn app.main:app --reload`. Para probar sin credenciales, configurar `DEMO_MODE=1`. Consultar README.md y .env.ejemplo para la configuración real. En Render conservar las variables de entorno existentes y desplegar el código actualizado; no sustituir las credenciales con valores de ejemplo.
## v24
- Cambio del color principal de la app a verde.
- Nuevo logo de Rumbo con conejo.
- Nuevos íconos de la app con conejo.
- Mascota de conejito añadida a la sección Pregunta.
- Actualización de caché del service worker.

## v27
- Se redujo el indicador de estado del usuario en la cabecera.
- Las fórmulas de apuntes se renderizan como ecuaciones visuales.
- El asterisco (*) se sustituye por el signo de multiplicación (×) en la visualización.

## v28
- Se ajustó el tamaño de las fórmulas para que coincida con el texto normal del apunte.

## v29
- Corrige la lectura de documentos en transacciones Firestore (registro, lectura, escritura y conflictos).
- Muestra el motivo del fallo de sincronización sin exponer credenciales.
- Conserva cambios locales pendientes y bloquea el cierre de sesión hasta guardarlos.
- Mantiene las correcciones visuales de v28.

## v31
- Nubi animado en la cabecera: parpadeo, orejas y pequeños saltos; balanceo durante la generación de respuestas.
- Avatares del historial estáticos, respeto a la preferencia de movimiento reducido y recurso SVG en caché offline.
- Se conserva la brújula de Rumbo y no se modifica la persistencia.

## v32
- Nubi interpreta pares de asteriscos como negrita en las respuestas nuevas y en el historial existente.
- Se conserva el tamaño y color del texto de las respuestas y se escapa el HTML no confiable.
- No cambia el almacenamiento ni la sincronización.

## v33
- Presentación compartida de Markdown y LaTeX en Nubi, apuntes, práctica, exámenes, trabajos y TeachBack/NeuroLearn.
- MathJax local (SVG), sin necesidad de CDN ni archivos de fuentes; caché offline actualizada.
- Conversión prudente de fórmulas antiguas con grupos, potencias y fracciones; texto original como respaldo.
- No se modifica el contenido almacenado ni la lógica de Firestore.
- Práctica configurable de 1 a 10 ejercicios y alcance por curso, semana o tema, con material pertinente.
- Simulacros con alcance configurable; límites visibles según modalidad. Práctica y examen de desarrollo con estados independientes.

## v34
- Examen: selección de una evaluación real del sílabo; alcance explícito o semanas confirmadas, sin temas posteriores.
- Se conserva la práctica libre por semana, tema o curso y el formato matemático de v33.
- Edición y extracción de semanas de evaluación; acceso desde el calendario sin iniciar un examen equivocado.


## v35
- Ensayo de sustentación en Trabajos con micrófono, audio adjunto o texto, documento y rúbrica, preguntas de seguimiento y feedback por turno.
- Se conservan las modalidades de examen escrito de desarrollo, alternativas y oral, vinculadas al sílabo.
- El audio y los ensayos no se guardan en Firestore; requieren conexión para el análisis.
