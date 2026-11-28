"""
config.py
---------
Ajustes generales del proyecto Espejo Emocional Generativo.

Todos los valores que se pueden configurar están aquí, en un único sitio,
para no tener "números mágicos" repartidos por el resto del código.
"""

# ---------------------------------------------------------------------------
# Cámara
# ---------------------------------------------------------------------------

# Índice de la webcam: 0 es la cámara por defecto del ordenador.
# Si tienes varias cámaras (por ejemplo, una externa por USB), prueba con 1, 2...
INDICE_CAMARA = 0

# Resolución que se le pide a la webcam.
# Si la cámara no la admite, OpenCV usará la más parecida que tenga.
ANCHO_CAMARA = 640
ALTO_CAMARA = 480

# Número de imágenes que se descartan justo al abrir la cámara.
# Muchas webcams dan las primeras imágenes oscuras mientras ajustan la luz.
FOTOGRAMAS_CALENTAMIENTO = 10


# ---------------------------------------------------------------------------
# Reconocimiento de emociones (DeepFace)
# ---------------------------------------------------------------------------

# Detector que usa DeepFace para localizar la cara en la imagen.
# "opencv" es el más rápido; "retinaface" es más preciso pero bastante más lento.
DETECTOR_CARAS = "opencv"

# Seguridad mínima (de 0 a 1) para aceptar que lo detectado es una cara.
UMBRAL_CONFIANZA_CARA = 0.5

# Porcentaje mínimo de la emoción dominante para considerar el resultado fiable.
# Por debajo, la cara no muestra una emoción clara.
UMBRAL_EMOCION_FIABLE = 40

# En la prueba en vivo, se analiza una de cada N imágenes de la cámara.
# Analizarlas todas haría el vídeo muy lento.
ANALIZAR_CADA_N_FOTOGRAMAS = 5