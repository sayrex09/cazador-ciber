# Verificación del software

Ejecutada el 24 de noviembre de 2026 en Windows, Python 3.13 y Edge instalado.

## Pruebas automáticas

```text
.venv/Scripts/python.exe -m pytest -q
43 passed, 2 subtests passed in 5.25s
```

Cubren conectores, parsing CDATA/JSF y detalle SERVIR, estados y bloqueo de LinkedIn, relevancia, historial/migración, fallos independientes, deduplicación por UID, vigencia en fecha local, exportación y neutralización de fórmulas CSV, panel/API y CLI.

## Búsqueda real integrada

CLI y botón del panel ejecutados; resultado leído de vuelta desde `data/resultado.json` y `/api/datos`. Ningún resultado sintético.

| Fuente | Leídas en última corrida | Relevantes |
|---|---:|---:|
| SERVIR | 1 | 1 |
| Computrabajo | 113 | 25 |
| Bumeran | 134 | 134 |
| Get on Board | 2 | 1 |

Resultado: 161 avisos con UID distintos, todos encontrados en la última búsqueda; 1 público y 160 privados. 17 avisos de prácticas y 8 junior según el título. UID distinto no garantiza una vacante distinta: puede haber republicaciones y coincidencias entre portales. Los conteos son una foto de esta corrida, no valores fijos del producto.

SERVIR recupera el perfil completo a través de «Ver más» y restaura el ViewState del listado. La oferta pública encontrada es un rol TI amplio, no un puesto exclusivamente de ciberseguridad: su formación sí menciona seguridad de la información/ciberseguridad. No se presenta como recomendación personalizada ni como elegibilidad confirmada.

## Navegador

Prueba en `tests/verificar_navegador.py`, evidencia en `data/qa/`:
- Escritorio 1440×1000 y móvil 390×844, sin desbordamiento horizontal.
- 20 filas en primera página, 161 avisos en API.
- Filtro de prácticas/junior: 25 avisos.
- Búsqueda sin coincidencias y limpiar filtros.
- Guardado persistente tras recargar; marcar/desmarcar postulación.
- Apertura de detalles y exportación HTTP CSV con BOM UTF-8.
- Cero errores de JavaScript.

El botón inició la búsqueda real y el backend concluyó con las cuatro fuentes OK; una primera espera de Playwright falló por usar evaluación de cadenas contra la CSP, no por una caída de la app. Se corrigió el arnés a aserciones de locator, sin debilitar la CSP, y se volvió a verificar el panel sobre los resultados terminados.

`start.sh --help` e `iniciar.bat --help` comprobados, ambos con salida 0. El panel se inicia mediante el lanzador, ligado solo a 127.0.0.1.

## Límites no resueltos por automatización

No se verifica que cada empresa siga admitiendo postulaciones; se debe confirmar en el origen. No se realizó ninguna postulación, envío de CV/correo ni login. No hay programación diaria. No se instala un ejecutable autónomo. Los portales pueden cambiar o bloquear el acceso; el panel informa esos errores conservando historial.

El motor Impeccable no pudo descargarse; el diseño y sus tokens se inspeccionaron manualmente, sin detector ni comp. Las capturas son evidencia de QA, no assets de la aplicación.

La revisión visual independiente concluyó **ship**, sin correcciones materiales dentro del alcance revisado. Evidencia y límites en `revision-ui.md`: escritorio y móvil revisados sobre capturas; no es una auditoría integral de seguridad ni una comprobación adicional de vigencia de las ofertas.
