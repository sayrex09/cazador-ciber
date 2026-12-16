# SUNAT: prácticas de Ingeniería de Sistemas e Informática

Fuente pedida: `https://unete.sunat.gob.pe/es/unete/form_proceso_convocatoria_nueva/search`.

## Qué se pudo y qué no

- **Portal oficial: bloqueado.** Con petición directa y con navegador, Cloudflare respondió «Sorry, you have been blocked» (HTTP 403, el 14/12/2026). No se intentó eludir el bloqueo. Por eso **no hay lectura automática del portal oficial ni de las convocatorias CAS (chamba)**; el panel solo enlaza «Únete SUNAT (oficial)» para consultarlo a mano.
- **Fuente integrada: `practicas_sunat`** («Practicas.pe (SUNAT)»), la página pública de SUNAT en el agregador Practicas.pe (`/pre-profesional-en-sunat-300.html`). Comprende prácticas preprofesionales y profesionales, no CAS. Es un tercero: el estado y los cierres deben confirmarse en SUNAT. Reutiliza el extractor de BCP/BBVA y solo descarga el detalle de los avisos *Vigentes*; cada aviso enlaza a su ficha y esta al PDF y al formulario de SUNAT.
- Sector: **Público**.

## Criterio de perfil (solo para esta fuente)

SUNAT casi no publica prácticas de ciberseguridad, así que el filtro de ciberseguridad vaciaría la fuente. En `config.json`:

- `fuentes_perfil_ti`: `["practicas_sunat"]`.
- `palabras_perfil_ti`: carreras de Sistemas/Informática (ingeniería de sistemas, informática, ingeniería de computación y sistemas, etc.).

Un aviso entra si cumple ciberseguridad **o** pide alguna de esas carreras en su texto; el motivo queda como «perfil Sistemas/Informática: …» para distinguirlo de una coincidencia de ciberseguridad. No se aplica a otras fuentes, no rescata títulos excluidos (p. ej. vigilante) y no implica que seas elegible: muchas veces la lista de carreras incluye otras y se exige ser estudiante o egresado.

```bash
./start.sh buscar --fuentes practicas_sunat
```

## Verificación (14/12/2026)

- Listado real: HTTP 200, 30 tarjetas, **todas Concluidas** (las últimas, PRA 006 y 007-2026, cerraron el 05/11/2026); 7 de ellas pedían Ingeniería de Sistemas. Resultado persistido: `estado=vacia`, `total=0` — **hoy no hay prácticas SUNAT vigentes en esta fuente**. No se inventó ninguna.
- La ruta con un aviso vigente se probó con una muestra controlada (se cambió únicamente el estado de una tarjeta real); no es un aviso abierto.
- Suite: **67 pruebas y 2 subtests aprobados**. Panel comprobado en Edge (filtro SUNAT, estado «Sin convocatorias vigentes», enlace oficial, 0 errores JS, sin desbordamiento a 390 px).
- El proceso del panel que ya estaba abierto no se reinició; carga este conector al cerrarlo y abrirlo de nuevo con `iniciar.bat`.
