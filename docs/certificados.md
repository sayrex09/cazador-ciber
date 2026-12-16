# Certificados por puesto

Agrupa las ofertas guardadas por tipo de puesto, extrae lo que cada aviso declara como cursos o certificados y lo enlaza con recursos verificados (gratis primero).

```bash
./start.sh certificados   # -> data/certificados.md y data/certificados.json
```

El panel lo muestra en **Certificados que piden los puestos** y, en cada oferta, en «Ver información» → «Formación que piden». Se recalcula al terminar cada búsqueda.

- **Avisos públicos (CAS, prácticas)**: se copia el campo «Cursos y/o programas de especialización». Suelen pedir cursos o diplomados con horas mínimas (24, 40, 90 h), no certificaciones de marca; un certificado gratuito con horas y entidad suele servir, pero confirma en las bases qué aceptan.
- **Avisos privados**: se toman las frases que mencionan certificación, diplomado o especialización.
- **Temas y alias**: `cazador/formacion.json`. **Recursos**: `cazador/recursos.json` (campo `temas` para enlazar). Costo `verificar` = la página no lo deja claro.
- No evalúa si cumples el requisito ni garantiza que una constancia sea aceptada. Las ofertas sin formación declarada no aparecen en las listas.
- Fuentes públicas peruanas incluidas: CAPACÍTA-T del MTPE (gratuito según sus preguntas frecuentes), cursos MOOC y talleres de la ENAP-SERVIR (gratuitos con certificado). Becas Grupo Romero requiere cuenta: su catálogo no fue revisado.
