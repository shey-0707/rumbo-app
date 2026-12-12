# Rumbo v21 — NeuroLearn detallado

Basado en v20. Se conserva el indicador de carga circular único y las integraciones de IA y almacenamiento.

- Construir mapa detallado: solicita a la IA entre 40 y 80 conceptos si el material lo permite, hasta 100 como objetivo máximo de la generación inicial, con 3 a 5 niveles cuando sean pertinentes. No se fuerza el número de conceptos ni se inventan temas para completar una cuota.
- Ampliar subconceptos: desde el panel de un concepto, solicita hasta 20 nuevos nodos por llamada (límite de ampliación acumulada de 160). Conserva los nodos y conexiones anteriores, elimina duplicados exactos normalizados y evita ciclos nuevos. Disponible con mapa real, no de demostración.
- Enfocar concepto: centra y amplía el concepto seleccionado. Se ajusta el tamaño de los nodos al espacio del grafo y se mantiene la vista general, zoom, búsqueda y dominio de TeachBack.
- La generación inicial usa el temario y los apuntes almacenados (hasta 48 000 caracteres de contexto); no vuelve a leer automáticamente los PDF originales. Una reconstrucción reemplaza el mapa anterior; la ampliación por rama lo conserva. El dominio se almacena por nombre de concepto.
- Una solicitud de IA por ampliación, sujeta a las cuotas de los proveedores. Si falla, se mantiene el mapa guardado.
- No hay cambios en las variables de entorno. Subir el contenido de `rumbo/` dentro de `rumbo-app/rumbo/` y desplegar en el servicio existente. El ZIP no contiene la base local ni credenciales.

Validación: 35 pruebas Python, 3 pruebas JS de lotes, pruebas JS de grafo (incluido mapa sintético de 128 nodos), sintaxis JS. No se verificó en navegador ni con credenciales de producción.
