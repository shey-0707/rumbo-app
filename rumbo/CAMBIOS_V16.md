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
