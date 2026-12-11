"""
emociones.py
------------
Información sobre las emociones que usa el proyecto:

- Traducción de las etiquetas de DeepFace (en inglés) al español.
- Conversión del porcentaje de intensidad en un nivel con palabras
  ("un poco", "bastante", "muy").

No usa ninguna IA: son datos y funciones sencillas que comparten
los demás módulos.
"""

# Las 7 emociones que reconoce DeepFace y su traducción para mostrarla.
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


# ---------------------------------------------------------------------------
# Datos para generar el prompt.
# Van en inglés porque los modelos de imágenes entienden mejor el inglés.
# ---------------------------------------------------------------------------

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

# Palabras clave que se ponen al PRINCIPIO del prompt final.
# El modelo de imágenes da más importancia a lo que va primero, así que
# esto garantiza que la imagen transmita la emoción correcta.
PALABRAS_CLAVE = {
    "happy": "joyful, cheerful, bright",
    "sad": "melancholic, sorrowful, gloomy",
    "angry": "furious rage, angry, aggressive, violent",
    "surprise": "astonishing, awe-inspiring, unexpected",
    "fear": "terrifying, eerie, ominous",
    "disgust": "disgusting, repulsive, grotesque",
    "neutral": "calm, serene, peaceful",
}

# Pistas visuales que se le dan a la IA de texto para cada emoción, para que
# la escena que invente transmita de verdad esa emoción (y no otra parecida:
# por ejemplo, que "enfadado" no salga como una escena de miedo).
# Incluyen animales, objetos y acciones, no solo paisajes.
# Solo las emociones de EMOCIONES_CON_PERSONAS tienen pistas con personas.
PISTAS_VISUALES = {
    "happy": ("a dog joyfully leaping through confetti, colorful balloons floating, "
              "a birthday cake with candles, bright flowers, warm sunlight, vivid warm colors"),
    "sad": ("an empty swing in the rain, a wilted flower, raindrops on a window, "
            "an abandoned teddy bear, a lonely bench, dim light, cold blue and grey tones"),
    # El enfado se nota en algo que ATACA o DESTROZA, no en un paisaje oscuro
    # (eso transmite miedo). Por eso las pistas son acción y agresividad.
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

# Tipos de escena: en cada imagen se elige uno al azar y la IA de texto tiene
# que usarlo. Así las imágenes no son siempre paisajes y hay mucha variedad.
TIPOS_DE_ESCENA = [
    "an animal doing something that shows the emotion",
    "a close-up of a meaningful object or detail",
    "everyday objects that tell a small story",
    "a surreal, symbolic or dreamlike composition",
    "a place or landscape",
]

# ---------------------------------------------------------------------------
# Personas en las imágenes
# ---------------------------------------------------------------------------

# Emociones en las que se ADMITEN personas "a medias" (manos, siluetas o de
# espaldas, nunca caras de cerca), porque a veces ayudan a transmitirlas:
# un puño golpeando una mesa (enfado) o una mano que se aparta de algo
# podrido (asco). En el resto de emociones las imágenes no llevan personas.
EMOCIONES_CON_PERSONAS = {"angry", "disgust"}

# Tipo de escena extra que solo se usa en las emociones de arriba.
TIPO_ESCENA_CON_PERSONAS = (
    "a person only partially shown (hands, a silhouette or seen from behind) "
    "reacting with the emotion"
)

# Norma sobre personas que recibe la IA de texto en cada caso.
NORMA_PERSONAS_PARCIALES = (
    "people are allowed only if they help to show the emotion, and only partially "
    "(hands, silhouettes or seen from behind), never close-up faces"
)
NORMA_SIN_PERSONAS = (
    "do NOT include or mention people, human figures, silhouettes, hands or faces; "
    "use animals, objects and places instead"
)

# Palabras que indican que hay personas en un prompt. En las emociones que no
# admiten personas, si la IA escribe alguna, el prompt se descarta.
PALABRAS_PERSONAS = {
    "person", "people", "man", "men", "woman", "women", "girl", "girls", "boy",
    "boys", "child", "children", "kid", "kids", "baby", "friends", "crowd",
    "human", "humans", "figure", "silhouette", "silhouettes", "lady", "couple",
    "family", "dancer", "dancers", "hand", "hands", "fist", "face", "faces",
}

# Estilos artísticos: también se elige uno al azar en cada imagen.
ESTILOS_ARTISTICOS = [
    "cinematic photograph",
    "digital painting",
    "oil painting",
    "3D render",
    "watercolor illustration",
]

# Cada nivel de intensidad, en inglés.
INTENSIDAD_EN = {
    "un poco": "slight",
    "bastante": "clear",
    "muy": "overwhelming",
}

# Escena de reserva para cada emoción, por si la IA de texto no está
# disponible (por ejemplo, si Ollama no está abierto).
ESCENAS_RESERVA = {
    "happy": "a golden retriever joyfully leaping through colorful confetti at a birthday party",
    "sad": "an empty swing moving in the rain in a lonely park, a wilted flower on the ground",
    "angry": "a snarling black wolf with bared teeth, raging flames, shattered glass flying",
    "surprise": "a gift box bursting open with magical light and sparkles, a startled cat",
    "fear": "glowing eyes behind a half-open door at the end of a dark corridor",
    "disgust": "rotting raw meat covered in maggots and flies, oozing slime, moldy grimy kitchen",
    "neutral": "a cup of tea on a wooden table by a window, a sleeping cat, soft daylight",
}


def traducir(emocion):
    """Devuelve la emoción en español. Ejemplo: 'happy' -> 'feliz'."""
    return EMOCIONES.get(emocion, emocion)


def nivel_intensidad(porcentaje):
    """Convierte un porcentaje (0-100) en un nivel. Ejemplo: 95 -> 'muy'."""
    for limite, nivel in NIVELES_INTENSIDAD:
        if porcentaje <= limite:
            return nivel
    return NIVELES_INTENSIDAD[-1][1]