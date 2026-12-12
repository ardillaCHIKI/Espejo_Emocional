"""
config.py - AJUSTES DEL PROYECTO
================================

Qué es:
    Todos los valores que se pueden cambiar están aquí, en un único sitio.
    Así no hay "números mágicos" repartidos por el código: si quieres cambiar,
    por ejemplo, el modelo de IA o la cámara, solo tocas este fichero.

Qué contiene:
    - Cámara
    - Reconocimiento de emociones (DeepFace)
    - IA de texto que escribe el prompt (Ollama)
    - IA de imágenes (FLUX, por internet)

Quién lo usa:
    Todos los demás ficheros lo importan con:  from espejo import config
"""

# ===========================================================================
# CÁMARA  (camara.py)
# ===========================================================================

# Qué cámara usar: 0 es la del ordenador. Si hay varias, prueba con 1, 2...
INDICE_CAMARA = 0

# Resolución que se le pide a la cámara (si no la admite, usa la más parecida).
ANCHO_CAMARA = 640
ALTO_CAMARA = 480

# Imágenes que se tiran al encender la cámara: las primeras salen oscuras
# mientras la cámara ajusta la luz.
FOTOGRAMAS_CALENTAMIENTO = 10


# ===========================================================================
# RECONOCIMIENTO DE EMOCIONES  (detector_emociones.py)
# ===========================================================================

# Método que usa DeepFace para ENCONTRAR la cara dentro de la imagen.
DETECTOR_CARAS = "opencv"

# Seguridad mínima (de 0 a 1) para aceptar que lo encontrado es una cara.
UMBRAL_CONFIANZA_CARA = 0.5

# Porcentaje mínimo para considerar que la emoción es clara ("fiable").
# Solo cambia el color del recuadro en el vídeo: verde si es fiable, naranja si no.
UMBRAL_EMOCION_FIABLE = 40

# Cuántas fotos se usan para hacer la MEDIA de las emociones.
# Con más fotos el resultado es más estable, pero tarda más.
FOTOS_PARA_PROMEDIAR = 5

# Cada cuántos segundos se guarda una foto del vídeo para hacer esa media.
PAUSA_ENTRE_FOTOS = 0.3


# ===========================================================================
# IA DE TEXTO QUE ESCRIBE EL PROMPT  (generador_prompt.py)
# ===========================================================================

# Modelo de lenguaje de Ollama. Hay que descargarlo antes con:
#     ollama pull llama3.2:3b
MODELO_TEXTO = "llama3.2:3b"

# "Creatividad" de la IA: 0 = escribe casi siempre lo mismo, 1 = muy variado.
TEMPERATURA_TEXTO = 0.9

# Cuántas palabras se le piden a la IA (mínimo, máximo)...
PALABRAS_PROMPT = (40, 60)
# ...y el corte de seguridad, por si escribe de más.
MAX_PALABRAS_PROMPT = 70

# Si en una emoción sin personas la IA escribe personas, se le pide otro
# prompt. Este es el número máximo de intentos antes de usar el de reserva.
INTENTOS_SIN_PERSONAS = 3


# ===========================================================================
# IA DE IMÁGENES: FLUX por internet  (generador_imagen.py)
# ===========================================================================

# Modelo de Cloudflare Workers AI. Necesita las claves del fichero .env.
MODELO_FLUX = "@cf/black-forest-labs/flux-1-schnell"

# Pasos de generación (de 1 a 8). Más pasos = más calidad, pero más lento.
PASOS_FLUX = 4

# Segundos máximos de espera a la respuesta de Cloudflare.
TIEMPO_MAXIMO_FLUX = 60

# Si se guardan las imágenes generadas, y en qué carpeta.
# Solo se guardan las imágenes de la IA, NUNCA las fotos de la cámara.
GUARDAR_IMAGENES = True
CARPETA_SALIDAS = "salidas"