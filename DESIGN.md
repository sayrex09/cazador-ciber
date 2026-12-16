---
name: Cazador Ciber
description: Estilos implementados del panel local de oportunidades de ciberseguridad.
colors:
  ink: "#172b40"
  muted: "#536678"
  line: "#d3dee6"
  paper: "#fff"
  ground: "#f3f6f8"
  blue: "#164f90"
  pale: "#e8f0f9"
  green: "#246548"
  red: "#a32c35"
  sidebar: "#fbfcfd"
  control-border: "#b7c6d3"
  control-border-hover: "#8da9c2"
  blue-hover: "#103f74"
  focus: "#e9a027"
  selection-bg: "#c3dafa"
  selection-text: "#142e51"
  scrollbar: "#9baebd"
  sector-border: "#d5e2f0"
  placeholder: "#627487"
  busy-text: "#17446c"
  error-bg: "#fff2f1"
  badge-bg: "#e8edf1"
  badge-text: "#3e5468"
  public-bg: "#e5edf9"
  public-text: "#244c7d"
  entry-bg: "#e6f3ec"
  entry-text: "#246046"
  new-text: "#235585"
  history-bg: "#f5ebdd"
  history-text: "#795321"
  toast-bg: "#17334d"
typography:
  body: {fontFamily: '"Segoe UI", system-ui, sans-serif', fontSize: "15px"}
  brand: {fontFamily: '"Segoe UI", system-ui, sans-serif', fontSize: "21px", fontWeight: 750, letterSpacing: "-.03em"}
  headline: {fontSize: "27px", fontWeight: 700, lineHeight: 1.2, letterSpacing: "-.035em"}
  job-title: {fontSize: "17px", lineHeight: 1.45, letterSpacing: "-.015em"}
  subtitle: {fontSize: "14px"}
  label: {fontSize: "13px", fontWeight: 600}
  button: {fontWeight: 600, lineHeight: 1.3}
  badge: {fontSize: "12px"}
rounded: {radius: "9px", control: "7px", badge: "4px", toast: "8px"}
spacing:
  gap-6: "6px"
  gap-7: "7px"
  gap-8: "8px"
  gap-10: "10px"
  gap-12: "12px"
  gap-14: "14px"
  gap-16: "16px"
  gap-18: "18px"
  gap-20: "20px"
components:
  button: {backgroundColor: "{colors.paper}", textColor: "{colors.ink}", typography: "{typography.button}", rounded: "{rounded.control}", padding: "9px 13px"}
  button-primary: {backgroundColor: "{colors.blue}", textColor: "{colors.paper}", typography: "{typography.button}", rounded: "{rounded.control}", padding: "9px 13px"}
  button-primary-hover: {backgroundColor: "{colors.blue-hover}"}
  search: {backgroundColor: "{colors.paper}", textColor: "{colors.ink}", rounded: "{rounded.control}", padding: "10px"}
  sector-selected: {backgroundColor: "{colors.pale}", textColor: "{colors.blue}", rounded: "{rounded.control}", padding: "10px"}
  tab-selected: {textColor: "{colors.blue}", rounded: "0px", padding: "10px 0"}
  badge-entry: {backgroundColor: "{colors.entry-bg}", textColor: "{colors.entry-text}", typography: "{typography.badge}", rounded: "{rounded.badge}", padding: "3px 7px"}
  job-row: {padding: "20px 0"}
  status: {backgroundColor: "{colors.paper}", textColor: "{colors.muted}", rounded: "{rounded.radius}", padding: "12px 15px"}
  empty: {textColor: "{colors.muted}", padding: "52px 20px"}
---

# Design System: Cazador Ciber

## Overview
Interfaz clara y compacta en español, con papel blanco sobre fondo gris azulado. Este documento registra el código existente; no declara aprobación visual ni una identidad nueva. Fuente: `@cazador/panel.html`; contexto: `@docs/PRODUCT.md` y `@docs/panel.md`.

## Colors
Azul para acciones, enlaces y selección; tinta y gris para lectura y metadatos. Verde para el indicador en reposo y etiquetas de entrada; rojo para fallos. Las etiquetas públicas, nuevas e históricas mantienen sus pares de fondo y texto. Los nueve primeros nombres corresponden a variables CSS existentes; los demás nombran literales observados, no variables nuevas ni rampas sintetizadas.

## Typography
Segoe UI con alternativas del sistema, sin descargas. La base no fija interlineado global: los párrafos usan 1.6; notas y pie, 1.65; el contenedor de detalles, 1.7. Los títulos de oferta heredan la negrita del h2 nativo. Detalles limitados a 78ch; texto del estado vacío, a 54ch. Conteos y fecha de actualización usan números tabulares.

## Layout
Cuadrícula de filtros (228px) y contenido flexible; área principal con máximo de 1600px y relleno `28px clamp(18px,3vw,42px)`. Filas separadas por líneas, con herramientas a la derecha y detalles debajo.
A 1000px o menos: lateral de 200px, principal `24px 20px`, herramientas bajo el título y cabecera de resultados apilada. A 650px o menos: filtros arriba, principal `22px 16px`, h1 de 24px, marca de 18px, ordenación a ancho completo y fuentes en dos columnas. Se ocultan lema, escudo, enlace CSV de cabecera y notas laterales según las reglas del código.

## Elevation & Depth
Superficies planas con bordes de 1px; sin sombras en las filas. Solo el aviso flotante tiene sombra, registrada en el sidecar junto con su posición. Sin degradados ni desenfoque.

## Shapes
Controles suavemente redondeados; etiquetas más rectas; pestañas sin redondeo, con subrayado de selección de 2px. El punto de estado es circular (50%). No hay tarjetas de oferta anidadas.

## Components
Botones blancos y acción principal azul; hover inmediato, sin transiciones declaradas. Deshabilitado: opacidad .58 y cursor de espera. Controles, enlaces y summary tienen foco visible de 3px con separación de 3px.
Sectores y seguimiento usan `aria-pressed`; pestañas, `aria-selected`. La fila incluye título, empresa, etiquetas, herramientas y details nativo. Los snippets del sidecar conservan estados implementados; no añaden variantes.
Solo el punto de búsqueda pulsa (`1.3s ease-in-out infinite`, opacidad .3 a mitad). La preferencia de movimiento reducido elimina animaciones y fuerza scroll automático. El aviso flotante desaparece a los 4500ms; no tiene animación de entrada.

## Do's and Don'ts
- Do mantener la tipografía del sistema, los bordes discretos y el foco visible implementado.
- Do conservar etiquetas textuales junto con los colores de estado.
- Don't introducir recursos remotos ni convertir las filas planas en tarjetas anidadas.
- Don't presentar los ejemplos de componentes como ofertas verificadas ni como aprobación del diseño.
