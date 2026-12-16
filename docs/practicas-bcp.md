# Practicas.pe: página BCP

Fuente indicada por el usuario: `https://www.practicas.pe/pre-profesional-en-bcp-25.html`.

## Integración

- Conector: `cazador/practicas_pe.py`, ID `practicas_bcp`, nombre visible **Practicas.pe (BCP)**.
- Se consulta esta página concreta, no todo el portal ni todas las convocatorias del banco.
- Solo se siguen los detalles con etiqueta **Vigente**. Los concluidos no se descargan como ofertas activas.
- El filtro usa el título, formación, requisitos y funciones; no anuncios publicitarios, menús ni recomendaciones genéricas.
- Es un agregador de terceros, no el portal oficial de BCP. La postulación y su elegibilidad se verifican en el origen.
- El cierre solo se toma cuando está informado en la tarjeta visible; no se inventa una fecha usando metadata contradictoria. En el aviso revisado, el texto visible señala que la entidad no especifica hasta cuándo postular, aunque JSON-LD contiene `validThrough`.
- No se cambió el perfil configurado, Lima, prioridad junior ni otras fuentes. Un enlace de prácticas no demuestra que el usuario sea estudiante ni elegible.

```bash
./start.sh buscar --fuentes practicas_bcp
./start.sh buscar --fuentes mef_practicas practicas_bcp
```

## Verificación real — 24/11/2026

La página devolvió HTTP 200. Se contaron 30 tarjetas: una vigente y 29 concluidas. La vigente, ID `71506`, es **Practicante de Cuentas Especiales**, Lima/híbrido, dirigida a estudiantes de Derecho. Se recuperaron sus requisitos reales y no alcanzó el filtro de ciberseguridad.

Resultado integrado leído de vuelta desde `/api/datos`:

```text
practicas_bcp: estado=ok, total=1, aceptadas=0, error=""
mef_practicas: estado=vacia, total=0, aceptadas=0, error=""
```

Las ofertas anteriores se conservaron como historial no verificado en esa búsqueda limitada. No se fabricaron vacantes de BCP para completar la lista.

Suite: **59 pruebas + 2 subtests aprobados**. En Edge se verificaron el filtro BCP con cero coincidencias, el estado «0 relevantes de 1 leídas», ausencia de errores JS y ausencia de desbordamiento a 390px. Captura en `data/practicas-pe/panel-bcp.png`.

El conector se ejecutó mediante el lanzador y se verificó su resultado. No se reinició el proceso ya abierto porque su reinicio no fue autorizado; ese proceso puede conservar el registro anterior de conectores hasta que se cierre y se vuelva a abrir naturalmente.
