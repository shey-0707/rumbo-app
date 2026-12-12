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
