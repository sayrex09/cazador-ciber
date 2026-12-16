# Análisis del CV frente al mercado

Compara tu CV con lo que piden las ofertas que ya buscó la aplicación, señala qué te falta y propone dónde aprenderlo. Todo es local: el CV no se envía a ningún servicio.

```bash
./start.sh buscar      # primero: reúne las ofertas (el CV se compara con sus descripciones)
./start.sh cv          # análisis -> data/cv_analisis.md y data/cv_analisis.json
```

El panel también lo muestra en **Mi CV frente al mercado** y lo recalcula al terminar cada búsqueda.

## Dónde poner el CV

Copia el CV a `data/cv/` (carpeta privada, fuera de Git). Se usa el primero que se pueda leer de `config.json` → `cv.rutas`:

1. `data/cv/main.tex` (tu fuente LaTeX; se prefiere si existe)
2. `data/cv/cv.pdf` (se leen las primeras `cv.paginas` páginas, 2 por defecto, para no contar los certificados anexos)

El `main.tex` original está en `CrossDevice\...\Download\Cristhian_Calloquispe_CV\main.tex`, pero es un marcador de sincronización con el celular («cloud file provider is not running») y no se puede leer desde el PC. Ábrelo desde Phone Link / «Mantener siempre en este dispositivo», o cópialo desde el celular, y déjalo en `data/cv/main.tex`.

## Qué mide y qué no

- **Demanda**: porcentaje de ofertas con descripción (≥200 caracteres) que mencionan la habilidad, por búsqueda de palabras en `cazador/taxonomia_cv.json` (sin tildes, palabra completa). Se calcula también para el segmento prácticas/junior.
- **Brecha**: habilidad pedida por al menos 3 ofertas y ausente de tu CV. **Fortaleza**: pedida y presente.
- **Observaciones del CV**: reglas verificables (ciclos contradictorios, nivel de inglés, ausencia de proyectos/GitHub, de cifras, de herramientas nombradas, certificaciones que el mercado pide). Cada una cita su dato.
- **No mide** tu nivel real, ni la calidad de redacción, ni si cumples los requisitos de una oferta concreta. Computrabajo no entrega descripciones, así que no cuenta. Las ofertas son una muestra de portales públicos, no del mercado entero, y las de entrada son pocas: sus cifras son orientativas.

## Recursos

`cazador/recursos.json` es un catálogo curado; cada entrada fue abierta y verificada en la fecha indicada en el archivo. «verificar» en costo significa que la página no lo dejaba claro: confírmalo antes de pagar. Una brecha sin recurso lo dice. Para ampliar o editar el catálogo basta con modificar el JSON (etiquetas = claves de `taxonomia_cv.json`).
