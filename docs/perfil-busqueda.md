# Perfil de búsqueda

Declarado por el usuario: ingeniero de Sistemas e Informática, 1 año de experiencia en sistemas y 0 en ciberseguridad.

- Guardado en config.json, campo perfil; incluido por el motor en las siguientes exportaciones JSON, sin modificar historial ni requisitos de las ofertas.
- Orden inicial del panel: Junior → Sin indicar → Prácticas → Senior. No se elimina ninguna fuente ni nivel.
- Ciudad objetivo Lima, guardada en config.json. La vista abre con Solo Lima activado; compara exclusivamente el campo ubicación, no la sede de la empresa ni palabras del título. No incluye lugares desconocidos, remoto sin ciudad, Arequipa ni Colima por coincidencia parcial. Limpiar filtros permite volver al historial completo. La exportación CSV actual sigue siendo del historial completo, no de la vista filtrada.
- Filtro independiente Solo puestos junior; prácticas siguen accesibles mediante el selector de nivel.
- Esta prioridad no afirma elegibilidad: un título junior puede exigir experiencia específica. No se inventan certificaciones, conocimientos ni experiencia en seguridad.

Verificación: 53 pruebas y 2 subtests aprobados; panel comprobado en Edge sobre 161 avisos del historial, 8 etiquetados Junior. Sin nuevos accesos a portales ni comprobación de vigencia en esta tarea. Filtros, persistencia, exportación, escritorio/móvil y cero errores JS verificados por tests/verificar_navegador.py. Ningún proceso reiniciado.

Pendiente anterior, no implementado por esta tarea: el enlace de prácticas del BCP proporcionado en el turno interrumpido todavía no es un conector. No se presenta como fuente integrada.
