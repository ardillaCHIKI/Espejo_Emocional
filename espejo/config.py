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

# Longitud del texto que escribe la IA de texto, en palabras:
# (mínimo, máximo) que se le piden, y el corte de seguridad por si se pasa.
# FLUX entiende textos largos, así que se le pueden dar escenas detalladas.
PALABRAS_PROMPT = (40, 60)
MAX_PALABRAS_PROMPT = 70

# En las emociones que no admiten personas (todas menos enfadado y asqueado,
# ver emociones.py), si la IA de texto escribe un prompt con personas se le
# pide otro; este es el número máximo de intentos antes de usar la reserva.
INTENTOS_SIN_PERSONAS = 3


# ---------------------------------------------------------------------------
# IA de imágenes: FLUX por internet (generador_imagen.py)
# ---------------------------------------------------------------------------

# Modelo de Cloudflare Workers AI que se usa.
# Necesita las claves de Cloudflare en el fichero .env (ver .env.ejemplo).
MODELO_FLUX = "@cf/black-forest-labs/flux-1-schnell"

# Pasos de generación (de 1 a 8). Con 4 ya sale con mucho detalle;
# más pasos = algo más de calidad, pero tarda más y gasta más uso gratuito.
PASOS_FLUX = 4

# Segundos máximos de espera a la respuesta de Cloudflare.
TIEMPO_MAXIMO_FLUX = 60

# Las imágenes generadas se guardan en esta carpeta (está en el .gitignore).
# Solo se guardan las imágenes creadas por la IA, nunca las fotos de la cámara.
GUARDAR_IMAGENES = True
CARPETA_SALIDAS = "salidas"