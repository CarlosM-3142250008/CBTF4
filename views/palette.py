"""Paleta institucional del CBTF No. 4.

Los seis colores base vienen de la identidad de la institución. El resto
son tintes derivados de esos mismos verdes para fondos, bordes y textos
secundarios: la paleta no incluye un neutro claro, así que se construye
mezclando el verde profundo con el arena para conservar la armonía.

Regla de uso:
- ``VERDE_PROFUNDO`` y ``VERDE_BOSQUE`` para superficies oscuras.
- ``VERDE_PRIMARIO`` para acciones, estados activos y acentos principales.
- ``VERDE_SALVIA`` para acentos secundarios e iconos decorativos.
- ``ARENA`` para el acento claro sobre fondos oscuros y selecciones suaves.
- ``OLIVA`` para texto principal y detalles neutros.
"""

# ----------------------------------------------------------------------
# Seis colores base de la institución
# ----------------------------------------------------------------------
VERDE_PROFUNDO = "#0F1F17"
VERDE_BOSQUE = "#1E3A2E"
VERDE_PRIMARIO = "#3E5A3F"
VERDE_SALVIA = "#6B7F67"
ARENA = "#C7CBB8"
OLIVA = "#3D4337"

# ----------------------------------------------------------------------
# Neutros claros derivados de la paleta
# ----------------------------------------------------------------------
FONDO = "#F4F5EE"
FONDO_ALTERNO = "#EEF1E8"
SUPERFICIE = "#FFFFFF"
SUPERFICIE_SUAVE = "#F8F9F3"
SUPERFICIE_TINTE = "#F2F4EC"
BORDE = "#E1E4D6"
BORDE_FUERTE = "#D2D7C4"

# ----------------------------------------------------------------------
# Texto
# ----------------------------------------------------------------------
TEXTO = OLIVA
TEXTO_TITULO = VERDE_BOSQUE
TEXTO_SUAVE = "#5F705A"
TEXTO_PLACEHOLDER = "#64735F"
TEXTO_INVERSO = "#F5F6EF"
TEXTO_INVERSO_SUAVE = "#A7B29E"
TEXTO_INVERSO_TENUE = "#8C9A85"

# ----------------------------------------------------------------------
# Acentos y estados
# ----------------------------------------------------------------------
ACENTO = VERDE_PRIMARIO
ACENTO_HOVER = "#324B34"
ACENTO_OSCURO_HOVER = "#4A6A4B"
ACENTO_SUAVE = "#E9EDE0"
ACENTO_SUAVE_HOVER = "#DCE2CF"
ACENTO_BORDE = "#C9D1BC"
ARENA_HOVER = "#D8DBC9"
ARENA_ACTIVA = "#BAC0A9"

NUEVO = VERDE_PRIMARIO
# La etiqueta "NUEVO" usa un azul claro independiente del acento verde.
ETIQUETA_NUEVO = "#C5E7F5"
ETIQUETA_NUEVO_TEXTO = "#1E4E60"
ENLACE = VERDE_PRIMARIO
ELIMINAR = "#8C4A42"
ELIMINAR_FONDO = "#F7EDEA"
ELIMINAR_BORDE = "#E4CCC6"
ERROR_OSCURO = "#E8B4AC"

# Superficies oscuras auxiliares
OSCURO_BORDE = "#2C4638"
OSCURO_ELEVADO = "#23392C"
OSCURO_LINEA = "#2A4434"
