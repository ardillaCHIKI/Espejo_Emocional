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
# Incluyen personas, animales, objetos y acciones, no solo paisajes.
PISTAS_VISUALES = {
    "happy": ("friends celebrating with confetti, a dog joyfully leaping, colorful balloons, "
              "dancing, warm sunlight, vivid warm colors, playful motion"),
    "sad": ("a lone person with an umbrella seen from behind, a wilted flower, an empty swing, "
            "raindrops on a window, dim light, cold blue and grey tones"),
    # El enfado se nota en algo que ATACA o DESTROZA, no en un paisaje oscuro
    # (eso transmite miedo). Por eso las pistas son acción y agresividad.
    "angry": ("a snarling wolf or charging bull with bared teeth, a fist smashing a table, "
              "plates and glass shattering, explosions and raging flames, intense red and "
              "black, harsh contrast, chaotic motion"),
    "surprise": ("a gift box bursting open with magical light, a startled cat jumping back, "
                 "fireworks, an unexpected giant creature, sparkles, wide dramatic angle"),
    "fear": ("a shadowy figure in a dark doorway, glowing eyes in the darkness, an old toy "
             "in an abandoned room, thick fog, long shadows, cold moonlight"),
    "disgust": ("rotting food and decaying raw meat, maggots and flies, a fridge full of mold, "
                "an overflowing grimy sink, cockroaches, oozing slime, sickly green and brown tones"),
    "neutral": ("a cup of tea on a wooden table, a person reading by a window seen from behind, "
                "a sleeping cat, soft daylight, balanced muted colors, simple composition"),
}

# Tipos de escena: en cada imagen se elige uno al azar y la IA de texto tiene
# que usarlo. Así las imágenes no son siempre paisajes y hay mucha variedad.
TIPOS_DE_ESCENA = [
    "an animal doing something that shows the emotion",
    "a person or people seen from behind or as silhouettes, in a situation that shows the emotion",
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
    "sad": "a lonely person with an umbrella seen from behind on an empty rainy street",
    "angry": "a snarling black wolf with bared teeth, raging flames, shattered glass flying",
    "surprise": "a gift box bursting open with magical light and sparkles, a startled cat",
    "fear": "a shadowy figure standing in the dark doorway of an abandoned house",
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