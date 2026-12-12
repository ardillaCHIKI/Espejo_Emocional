"""
emociones.py - DATOS SOBRE LAS EMOCIONES
========================================

Qué es:
    Un "diccionario" del proyecto: traducciones, niveles de intensidad y todo
    lo que necesita la IA de texto para describir cada emoción.
    No tiene IA: solo datos y dos funciones sencillas.

Qué contiene:
    Para mostrar al usuario (en español):
        - EMOCIONES:           traducción de las 7 emociones de DeepFace.
        - NIVELES_INTENSIDAD:  porcentaje -> "un poco", "bastante" o "muy".
        - traducir(), nivel_intensidad()

    Para escribir el prompt (en inglés, porque la IA de imágenes lo entiende mejor):
        - EMOCIONES_EN:        cómo se nombra cada emoción.
        - INTENSIDAD_EN:       cada nivel de intensidad en inglés.
        - PALABRAS_CLAVE:      palabras que se ponen al principio del prompt.
        - PISTAS_VISUALES:     ideas de qué dibujar para cada emoción.
        - TIPOS_DE_ESCENA:     un animal, un objeto, un paisaje... (se elige uno al azar).
        - ESTILOS_ARTISTICOS:  fotografía, óleo, acuarela... (se elige uno al azar).
        - ESCENAS_RESERVA:     escena preparada por si la IA de texto no responde.

    Reglas sobre personas en las imágenes:
        - EMOCIONES_CON_PERSONAS, TIPO_ESCENA_CON_PERSONAS,
          NORMA_PERSONAS_PARCIALES, NORMA_SIN_PERSONAS, PALABRAS_PERSONAS.

Quién lo usa:
    detector_emociones.py, generador_prompt.py, visualizacion.py
"""

# ===========================================================================
# PARA MOSTRAR AL USUARIO (en español)
# ===========================================================================

# Las 7 emociones que reconoce DeepFace (en inglés) y su traducción.
EMOCIONES = {
    "happy": "feliz",
    "sad": "triste",
    "angry": "enfadado",
    "surprise": "sorprendido",
    "fear": "asustado",
    "disgust": "asqueado",
    "neutral": "neutral",
}

# Niveles de intensidad: (porcentaje máximo, palabra).
# Ejemplo: 30 % -> "un poco", 60 % -> "bastante", 95 % -> "muy".
NIVELES_INTENSIDAD = [
    (40, "un poco"),
    (75, "bastante"),
    (100, "muy"),
]


def traducir(emocion):
    """Devuelve la emoción en español. Ejemplo: "happy" -> "feliz"."""
    return EMOCIONES.get(emocion, emocion)


def nivel_intensidad(porcentaje):
    """Convierte un porcentaje (0-100) en un nivel. Ejemplo: 95 -> "muy"."""
    for limite, nivel in NIVELES_INTENSIDAD:
        if porcentaje <= limite:
            return nivel
    return "muy"


# ===========================================================================
# PARA ESCRIBIR EL PROMPT (en inglés)
# ===========================================================================

# Cómo se nombra cada emoción al pedirle el prompt a la IA de texto.
# "neutral" también genera imagen: se interpreta como calma y equilibrio.
EMOCIONES_EN = {
    "happy": "joy and happiness",
    "sad": "sadness and melancholy",
    "angry": "anger and rage",
    "surprise": "surprise and amazement",
    "fear": "fear and tension",
    "disgust": "disgust and repulsion",
    "neutral": "calm, serenity and balance",
}

# Cada nivel de intensidad, en inglés.
INTENSIDAD_EN = {
    "un poco": "slight",
    "bastante": "clear",
    "muy": "overwhelming",
}

# Palabras que se ponen al PRINCIPIO del prompt final. La IA de imágenes da
# más importancia a lo que lee primero, así que esto asegura la emoción.
PALABRAS_CLAVE = {
    "happy": "joyful, cheerful, bright",
    "sad": "melancholic, sorrowful, gloomy",
    "angry": "furious rage, angry, aggressive, violent",
    "surprise": "astonishing, awe-inspiring, unexpected",
    "fear": "terrifying, eerie, ominous",
    "disgust": "disgusting, repulsive, grotesque",
    "neutral": "calm, serene, peaceful",
}

# Ideas de qué dibujar para cada emoción, para que la IA de texto no la
# confunda con otra (por ejemplo, que "enfadado" no parezca una escena de miedo).
PISTAS_VISUALES = {
    "happy": ("a dog joyfully leaping through confetti, colorful balloons floating, "
              "a birthday cake with candles, bright flowers, warm sunlight, vivid warm colors"),
    "sad": ("an empty swing in the rain, a wilted flower, raindrops on a window, "
            "an abandoned teddy bear, a lonely bench, dim light, cold blue and grey tones"),
    # El enfado se nota en algo que ATACA o ROMPE, no en un paisaje oscuro.
    "angry": ("a snarling wolf or charging bull with bared teeth, a clenched fist smashing "
              "a table, plates and glass shattering, explosions and raging flames, intense "
              "red and black, harsh contrast, chaotic motion"),
    "surprise": ("a gift box bursting open with magical light, a startled cat jumping back, "
                 "fireworks, an unexpected giant creature, sparkles, wide dramatic angle"),
    "fear": ("glowing eyes in the darkness, a creaking door opening onto a dark corridor, "
             "an old toy in an abandoned room, thick fog, long shadows, cold moonlight"),
    "disgust": ("rotting food and decaying raw meat, maggots and flies, a fridge full of mold, "
                "a hand pulling back from a slimy moldy sandwich, an overflowing grimy sink, "
                "cockroaches, oozing slime, sickly green and brown tones"),
    "neutral": ("a cup of tea on a wooden table, an open book by a window, a sleeping cat, "
                "soft daylight, balanced muted colors, simple composition"),
}

# Tipos de escena: en cada imagen se elige uno al azar, para que haya
# variedad y no salgan siempre paisajes.
TIPOS_DE_ESCENA = [
    "an animal doing something that shows the emotion",
    "a close-up of a meaningful object or detail",
    "everyday objects that tell a small story",
    "a surreal, symbolic or dreamlike composition",
    "a place or landscape",
]

# Estilos artísticos: también se elige uno al azar en cada imagen.
ESTILOS_ARTISTICOS = [
    "cinematic photograph",
    "digital painting",
    "oil painting",
    "3D render",
    "watercolor illustration",
]

# Escena preparada para cada emoción, por si la IA de texto no responde
# (por ejemplo, si Ollama está cerrado). Ninguna lleva personas.
ESCENAS_RESERVA = {
    "happy": "a golden retriever joyfully leaping through colorful confetti at a birthday party",
    "sad": "an empty swing moving in the rain in a lonely park, a wilted flower on the ground",
    "angry": "a snarling black wolf with bared teeth, raging flames, shattered glass flying",
    "surprise": "a gift box bursting open with magical light and sparkles, a startled cat",
    "fear": "glowing eyes behind a half-open door at the end of a dark corridor",
    "disgust": "rotting raw meat covered in maggots and flies, oozing slime, moldy grimy kitchen",
    "neutral": "a cup of tea on a wooden table by a window, a sleeping cat, soft daylight",
}


# ===========================================================================
# REGLAS SOBRE PERSONAS EN LAS IMÁGENES
# ===========================================================================

# Solo en estas emociones se ADMITEN personas, y a medias (manos, siluetas
# o de espaldas), porque ayudan a transmitirlas: un puño golpeando una mesa
# (enfado) o una mano que se aparta de algo podrido (asco).
EMOCIONES_CON_PERSONAS = {"angry", "disgust"}

# Tipo de escena extra que solo se usa en esas dos emociones.
TIPO_ESCENA_CON_PERSONAS = (
    "a person only partially shown (hands, a silhouette or seen from behind) "
    "reacting with the emotion"
)

# Norma que recibe la IA de texto, según la emoción.
NORMA_PERSONAS_PARCIALES = (
    "people are allowed only if they help to show the emotion, and only partially "
    "(hands, silhouettes or seen from behind), never close-up faces"
)
NORMA_SIN_PERSONAS = (
    "do NOT include or mention people, human figures, silhouettes, hands or faces; "
    "use animals, objects and places instead"
)

# Palabras que delatan que hay personas en un prompt. Se usan para filtrar
# los prompts de las emociones que no admiten personas.
PALABRAS_PERSONAS = {
    "person", "people", "man", "men", "woman", "women", "girl", "girls", "boy",
    "boys", "child", "children", "kid", "kids", "baby", "friends", "crowd",
    "human", "humans", "figure", "silhouette", "silhouettes", "lady", "couple",
    "family", "dancer", "dancers", "hand", "hands", "fist", "face", "faces",
}