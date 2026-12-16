ship

## persistence
- Revisión independiente acotada, sin modificar código. Evidencia: `data/qa/desktop.png` (1440×3891), `mobile.png` (390×5679), recortes superiores y finales a escala legible; `data/qa/navegador.json`; lectura de `cazador/panel.html`, `cazador/web.py`, producto, dirección y tokens.
- El registro QA declara 0 errores JS, 161 ofertas, 20 filas iniciales, 25 resultados de entrada y seguimiento persistente/postulación comprobados. No se repitieron pruebas de navegador en esta revisión. El código respalda localStorage con aviso si no puede guardar; la interfaz explica que el seguimiento pertenece a este navegador.
- Resultado persistido únicamente en este documento.

## fidelity
- **TYPE:** Segoe UI/sistema, títulos de oferta reconocibles, metadatos secundarios legibles y controles con etiquetas en español. Coincide con DESIGN.md.
- **MATERIAL:** filas planas con separadores, controles blancos y azul para selección/acción. Sin imágenes decorativas, recursos remotos ni tarjetas anidadas.
- **GROUND:** fondo gris azulado y superficies claras; filtros laterales en escritorio, arriba en móvil. Las filas y acciones se reordenan sin recortes observados a 390 px.
- Procedencia explícita por fila, historial diferenciado por código y advertencia de vigencia en el pie. Estado de fuentes visible y consistente con el JSON guardado: SERVIR 1, Computrabajo 25, Bumeran 134 y Get on Board 1 ofertas aceptadas. Es evidencia de la búsqueda del 24/11/2026, no comprobación independiente de que sigan abiertas.
- Los enlaces externos se restringen a HTTPS y usan noopener/noreferrer; datos de ofertas se insertan mediante textContent. SERVIR explica su navegación manual. El servidor se limita a loopback, valida Host y protege la búsqueda con token/origen.

## ceiling
- Adecuado para Operate: herramienta local sencilla para comparar y seguir oportunidades públicas/privadas en Perú, no escaparate de diseño ni servicio de postulación automática.
- Flujo manual degradado: motor de diseño/contexto sin descarga por red, sin seed/comp, detector ni torneo visual; no se inició navegador ni se consultó la red. Esto no bloquea el alcance real solicitado. No equivale a una auditoría de seguridad integral.
- En móvil los filtros ocupan casi el primer viewport y CSV se oculta en cabecera; son límites de comodidad, no impedimentos para revisar, filtrar, seguir y abrir ofertas. Exportación disponible en la experiencia principal de escritorio.

## material_fixes
- Ninguno: no se identificó un problema material de usabilidad, seguridad o veracidad que impida entregar este panel dentro del alcance revisado. No requiere recaptura ni reconstrucción.

## keep
- Mantener búsqueda principal clara, filtros por sector/nivel/fuente y acceso directo a prácticas/junior.
- Mantener seguimiento en la fila, detalles nativos desplegables, paginación y enlaces originales.
- Mantener estados de fuentes, fechas, avisos de historial y límites explícitos: no evalúa CV, no garantiza vigencia y no envía postulaciones.

Questions skipped: 0 problemas materiales; revisión de cierre acotada, sin decisiones de rediseño pendientes.
