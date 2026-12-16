# Practicas.pe: BBVA

Fuente indicada: `https://www.practicas.pe/pre-profesional-en-bbva-banco-continental-194.html`.

Conector `practicas_bbva`, nombre **Practicas.pe (BBVA)**. Reutiliza la extracción de BCP en `cazador/practicas_pe.py`, conservando URL, empresa e identidad de fuente independientes. No cambia el perfil del usuario ni sus filtros. Se mantienen MEF, BCP y las demás fuentes.

```bash
./start.sh buscar --fuentes practicas_bbva
./start.sh buscar --fuentes mef_practicas practicas_bcp practicas_bbva
```

## Verificación real del 24/11/2026

El listado devolvió HTTP 200 y 30 tarjetas: una vigente y 29 concluidas. Solo se descargó el detalle de la vigente:

- **Programa de Prácticas 2027-I**, ID `70942`.
- Empresa publicada: BBVA BANCO CONTINENTAL.
- Lima; prácticas preprofesionales. La tarjeta indica Presencial, pero los beneficios del detalle mencionan modalidad híbrida: confirmar la modalidad en la postulación, no prometer una por inferencia.
- Dirigido a estudiantes que estén a un año de graduarse, de distintas carreras, incluidas Sistemas e Informática.
- Cierre visible: **30/11/2026**. El ciclo 2027-I no significa que la inscripción termine en 2027.
- Los requisitos publicados no mencionan ciberseguridad: resultado `ok`, `total=1`, `aceptadas=0`. No se convierte un programa general en una vacante especializada.

Resultado persistido en `data/resultado.json` y leído desde `/api/datos`. En Edge se comprobaron el filtro BBVA aun con cero coincidencias, enlace exacto al origen, estado de fuente, ausencia de errores JavaScript y de desbordamiento a 390px. Captura: `data/practicas-pe/panel-bbva.png`.

**61 pruebas y 2 subtests aprobados**, incluida regresión de BCP. Muestras reales en `tests/fixtures/practicas_bbva*.html`. Verificación visual repetible con `tests/verificar_fuentes_practicas.py` tras una búsqueda de BBVA.

No se reinició el proceso previamente abierto, cuyo reinicio no había sido autorizado; el registro nuevo se carga al cerrar y volver a abrir el programa. No se realizó login ni postulación. Practicas.pe es un agregador, no el portal oficial de BBVA.
