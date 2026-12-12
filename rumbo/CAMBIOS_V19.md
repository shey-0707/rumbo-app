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
