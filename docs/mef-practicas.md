# Fuente: Prácticas del MEF

El enlace proporcionado por el usuario es un wrapper institucional cuyo iframe carga `https://www.mef.gob.pe/convocas/index_practicas.php`. No corresponde al portal CAS ni a la Ley del Servicio Civil; esos módulos no se añadieron por inferencia.

## Funcionamiento

- Conector `cazador/mef.py`, registrado como `mef_practicas` y visible como **MEF Prácticas**.
- Descubre en el índice el período publicado más reciente y consulta solo su enlace `estado=VIGENTES`. Respeta el `<base href>` del documento para resolver rutas.
- No descarga ni presenta procesos concluidos, desiertos o cancelados como vigentes. No utiliza el archivo histórico para llenar una lista vacía.
- Las bases se abren por el visor público `apps4.mineco.gob.pe/ConvMEF/Visor/LSWEB/index?ID_DOC=...`. El PDF real está en el iframe `Reporte/ViewDPF.aspx`; se usa su enlace real, sin generar ni adivinar identificadores.
- Extrae texto con pypdf y aplica el mismo filtro de ciberseguridad a título y bases. Límite de PDF: 20 MiB/60 páginas. Un PDF escaneado o ilegible se informa como revisión manual, nunca como cero coincidencias confirmado.
- No entra al sistema de postulación ni utiliza cuentas. Que un proceso esté en VIGENTES no demuestra que la inscripción siga abierta: debe verificarse el cronograma de las bases.

```bash
./start.sh buscar --fuentes mef_practicas
```

Las otras fuentes e historial se conservan. Una búsqueda limitada a MEF marca los registros anteriores de otras fuentes como historial no verificado en esa corrida, sin borrarlos.

## Verificación del 24 de noviembre de 2026

- Wrapper, índice y tabla oficial revisados en navegador real.
- Conector ejecutado desde el lanzador: **`vacia`, 0 convocatorias vigentes, sin error** en el período 2026.
- Las bases de una convocatoria **concluida**, ID documental `1033907`, se leyeron únicamente para verificar el extractor: PDF real de 8 páginas y 24 731 caracteres. No se incorporó como oferta activa.
- Muestras reales de tabla vacía, filas concluidas y primera página de esas bases en `tests/fixtures/`; cualquier estado modificado en las pruebas está identificado como muestra controlada y no se escribe a resultados de producción.
- Suite tras la integración: **52 pruebas + 2 subtests aprobados**.

Prueba de filtro visual y estado de fuente en el panel: ver evidencia `data/qa/`.
