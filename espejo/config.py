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
FOTOGRAMAS_CALENTAMIENTO = 10


# ---------------------------------------------------------------------------
# Reconocimiento de emociones (DeepFace)
# ---------------------------------------------------------------------------

# Detector que usa DeepFace para localizar la cara en la imagen.
DETECTOR_CARAS = "opencv"

# Seguridad mínima (de 0 a 1) para aceptar que lo detectado es una cara.
UMBRAL_CONFIANZA_CARA = 0.5

# Porcentaje mínimo de la emoción dominante para considerar el resultado fiable.
# Por debajo, la cara no muestra una emoción clara.
UMBRAL_EMOCION_FIABLE = 40

# Número de fotos que se analizan para hacer la media de las emociones.
# Con más fotos el resultado es más estable, pero tarda más.
FOTOS_PARA_PROMEDIAR = 5

# Segundos de espera entre cada foto de la ráfaga.
PAUSA_ENTRE_FOTOS = 0.3


# ---------------------------------------------------------------------------
# IA de texto que escribe el prompt (Ollama)
# ---------------------------------------------------------------------------

# Modelo de lenguaje que usa Ollama. Hay que descargarlo antes con:
#     ollama pull llama3.2:3b
MODELO_TEXTO = "llama3.2:3b"

# "Creatividad" de la IA de texto: 0 = escribe casi siempre lo mismo,
# 1 = escenas muy variadas. Con 0.9 cada foto da una escena distinta.
TEMPERATURA_TEXTO = 0.9

# Longitud máxima del texto que escribe la IA, en palabras.
# El modelo de imágenes solo lee los primeros 77 "tokens" (trozos de palabra,
# las comas también cuentan) y corta el resto. 35 palabras + las palabras
# clave del principio quedan por debajo de ese límite.
MAX_PALABRAS_PROMPT = 35


# ---------------------------------------------------------------------------
# IA de imágenes (diffusers)
# ---------------------------------------------------------------------------

# Modelo que convierte el prompt en una imagen. SD-Turbo es una versión
# "destilada" (simplificada) de Stable Diffusion: genera la imagen en 1 solo
# paso, así que es mucho más rápido y ligero que el Stable Diffusion normal.
MODELO_IMAGEN = "stabilityai/sd-turbo"

# Pasos de generación: 1 es lo más rápido; con 2-4 sale algo más detallada.
PASOS_IMAGEN = 1

# Tamaño de la imagen en píxeles (SD-Turbo está pensado para 512 x 512).
TAMANO_IMAGEN = 512

# Dónde se genera la imagen:
# - "auto": usa la tarjeta gráfica NVIDIA si la hay y, si no, el procesador.
# - "cpu": usa siempre el procesador (más lento, pero funciona en cualquier
#   ordenador y no depende de la memoria de la tarjeta gráfica).
DISPOSITIVO_IMAGEN = "auto"

# Las imágenes generadas se guardan en esta carpeta (está en el .gitignore).
# Solo se guardan las imágenes creadas por la IA, nunca las fotos de la cámara.
GUARDAR_IMAGENES = True
CARPETA_SALIDAS = "salidas"