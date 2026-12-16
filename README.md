# Cazador Ciber

Buscador local de oportunidades de **ciberseguridad para Perú**, en entidades públicas y empresas privadas. No usa GPU, no pide contraseñas y no postula por ti.

## Abrir

Doble clic en **`iniciar.bat`**. Se abre el panel en tu navegador. Mantén abierta la ventana del programa y pulsa **Buscar ofertas**. La primera búsqueda puede tardar unos minutos; se muestra el estado de cada fuente.

En Git Bash:

```bash
./start.sh
```

El panel escucha solo en `127.0.0.1:8766`. Si el puerto está ocupado:

```bash
./start.sh web --puerto 8767
```

### Qué puedes hacer

- Filtrar sector público/privado, fuente y nivel: prácticas, junior, senior o sin indicar.
- Buscar por puesto, empresa, ubicación o tecnología.
- Leer coincidencias y descripción cuando la fuente la entrega.
- Guardar, descartar y marcar una postulación (seguimiento local del navegador; no envío automático).
- Abrir la oferta original. En SERVIR se abre el buscador oficial; busca el título y entidad indicados, pues no hay enlace individual estable.
- Exportar el historial a **CSV compatible con Excel**.
- Distinguir ofertas nuevas, encontradas en la última búsqueda e historial anterior no verificado ahora.

## Fuentes y límites

Los conectores consultan Practicas.pe (las páginas de BCP, BBVA y SUNAT indicadas), MEF Prácticas (el portal institucional enlazado por el usuario), SERVIR/Talento Perú, Computrabajo, Bumeran y la API de Get on Board. La conectividad real de cada uno aparece en el panel: un bloqueo, cambio de formato o error de red se informa, no se reemplaza con ofertas inventadas. LinkedIn se ofrece como enlace de búsqueda manual, no como scraper.

El puntaje es una **heurística por palabras clave**, no un análisis de CV. “Sin indicar” significa que el título no permite inferir nivel; revisa siempre las bases. Un puesto público cuyo perfil contiene términos de seguridad puede ser un rol TI más amplio. Las ofertas privadas visibles pueden haber dejado de admitir postulaciones. Remoto no garantiza elegibilidad desde Perú: verifica restricciones y zona horaria.

Las convocatorias con cierre conocido anterior a hoy se excluyen del resultado. El historial conserva datos previos si una fuente falla y los distingue de las ofertas encontradas ahora. No promete cobertura exhaustiva ni deduplicación perfecta entre portales.

No elude CAPTCHA, login ni bloqueos. Hay pausas entre solicitudes y el panel impide búsquedas simultáneas y exige un minuto entre inicios. Revisa las condiciones de cada portal antes de usarlo de forma intensiva. No se crea tarea programada ni se mandan correos.

## Configuración

El perfil actual registra Ingeniería de Sistemas e Informática, 1 año en sistemas y 0 en ciberseguridad. El panel inicia con **Puestos junior primero**: ordena Junior, Sin indicar, Prácticas y Senior; el filtro **Solo puestos junior** no incluye prácticas. Los otros niveles siguen disponibles. Es una prioridad de revisión por título, no una validación de requisitos ni una conversión del año en sistemas a experiencia específica en ciberseguridad. Las siguientes exportaciones JSON incluyen el perfil guardado en `config.json`.

Edita `config.json` para cambiar consultas, palabras clave, mínimo de relevancia, páginas y pausa entre solicitudes. Los cambios se aplican en la siguiente búsqueda. No guardes credenciales allí.

## Archivos generados

Todo se guarda dentro de `data/` (ignorada por Git):

- `resultado.json`: último resultado y estado de fuentes.
- `ofertas.csv`: exportación del historial; no contiene el seguimiento privado del navegador.
- Base SQLite: historial persistente de ofertas y fechas de primera/última detección.

No borres `data/` si quieres conservar tu historial. Las marcas de guardada/postulada/descartada viven en el almacenamiento local del navegador, no en la base SQLite; cambia de puerto o navegador y serán un seguimiento separado.

## Ejecución sin panel

```bash
./start.sh buscar
./start.sh buscar --fuentes servir bumeran
```

En Windows también: `iniciar.bat buscar`.

## Preparar otro equipo / desarrollo

Requiere Internet para buscar e instalar dependencias. Con [uv](https://docs.astral.sh/uv/getting-started/installation/) instalado, el lanzador crea automáticamente un entorno Python 3.13 si falta. Las versiones resueltas están en `uv.lock`.

```bash
uv sync --python 3.13
uv run pytest -q
```

El proyecto no requiere Docker, cuentas de portales, claves de IA ni servicios de pago. No es un ejecutable independiente; `iniciar.bat` es el acceso de Windows.

## Si lo recibes de otra persona

1. Necesitas Windows con [uv](https://docs.astral.sh/uv/) instalado (el primer `iniciar.bat` prepara Python 3.13 y las dependencias).
2. Tu CV: copia `main.tex` o `cv.pdf` a `data/cv/` (esa carpeta no se sube a Git). Luego `./start.sh cv` genera el análisis de brechas.
3. Tus constancias: crea `data/cv/constancias.json` con `nombre`, `entidad`, `horas` y `temas` (ver `cazador/formacion.json` para los temas); con eso `./start.sh certificados` compara tus horas con lo que piden los avisos públicos.
4. Ajusta en `config.json` el perfil y las palabras clave. El filtro «Cerca de La Victoria» del panel usa distritos fijos en `cazador/panel.html`; cámbialos por tu zona.
5. Fuentes añadidas: Convocatorias de Trabajo (prácticas y CAS de TI), Practicas.pe sector público, SBN/SUNAT vía Practicas.pe. Más detalle en `docs/`.

Los datos de cada portal son de terceros: confirma siempre las bases en la fuente original.
