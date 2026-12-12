# Rumbo v18 — disponibilidad de IA

- Conserva Gemini directo, Gemma mediante OpenRouter y Ollama. En `IA_LOCAL=auto` conserva el diagnóstico de Gemini incluso cuando falla la alternativa.
- OpenRouter devuelve HTTP 429 a la aplicación cuando se agota su capacidad. Se respeta `Retry-After` cuando indica una espera breve (máximo 10 segundos y un reintento). No se insiste con otro modelo si el proveedor identifica un límite general de OpenRouter.
- Respaldo gratuito opcional: `OPENROUTER_FREE_FALLBACK=openrouter/free`. Permite que OpenRouter seleccione otro modelo gratuito compatible; puede implicar otro proveedor subyacente y otra calidad de respuesta. No activa modelos de pago. No es una garantía de cuota ni una manera de superar límites de cuenta. Por defecto está desactivado; se activa explícitamente en Environment de Render si se acepta el cambio de modelo.
- No se modifican Firestore, usuarios, cursos, ni el procesamiento por lotes de v17. No se generan apuntes falsos cuando la IA falla.

## Render
Conservar el servicio y credenciales. `IA_LOCAL=auto` permite Gemini primero, alternativa si no está disponible. Revisar las cuotas en https://aistudio.google.com/rate-limit y https://openrouter.ai/settings/keys. No compartir las claves. Si ambos servicios alcanzan sus límites, volver a probar después de su restablecimiento.

## Verificación
Pruebas locales con respuestas simuladas; no se accedió a credenciales ni se verificó la cuota de producción.
