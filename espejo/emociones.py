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
    "angry": "furious, raging, aggressive",
    "surprise": "astonishing, awe-inspiring, unexpected",
    "fear": "terrifying, eerie, ominous",
    "disgust": "disgusting, repulsive, grotesque",
    "neutral": "calm, serene, peaceful",
}

# Pistas visuales que se le dan a la IA de texto para cada emoción, para que
# la escena que invente transmita de verdad esa emoción (y no otra parecida:
# por ejemplo, que "enfadado" no salga como una escena de miedo).
PISTAS_VISUALES = {
    "happy": "warm sunlight, vivid warm colors, celebration, flowers, open spaces",
    "sad": "rain, empty places, loneliness, dim light, cold blue and grey tones",
    "angry": ("explosive energy, raging fire and flames, smashed and broken objects, "
              "violent storm, sharp jagged shapes, intense red and black, high contrast"),
    "surprise": "sudden bursts of light and color, unexpected magical things, wide dramatic views",
    "fear": "darkness, thick fog, long shadows, abandoned places, cold moonlight",
    "disgust": ("rotting food and decaying raw meat, maggots and flies, mold, "
                "oozing slime, grimy textures, sickly green and brown tones"),
    "neutral": "still water, soft daylight, minimal composition, balanced muted colors",
}

# Cada nivel de intensidad, en inglés.
INTENSIDAD_EN = {
    "un poco": "slight",
    "bastante": "clear",
    "muy": "overwhelming",
}

# Escena de reserva para cada emoción, por si la IA de texto no está
# disponible (por ejemplo, si Ollama no está abierto).
ESCENAS_RESERVA = {
    "happy": "a sunlit field of wildflowers at golden hour, warm vibrant colors",
    "sad": "an empty city street in the rain at dusk, blue and grey tones",
    "angry": "a city street engulfed in raging flames, smashed cars, violent red storm",
    "surprise": "colorful fireworks bursting over a night sky, sparkling lights",
    "fear": "a dark misty forest at night, twisted trees, cold moonlight",
    "disgust": "rotting raw meat covered in maggots and flies, oozing slime, moldy grimy kitchen",
    "neutral": "a still lake at dawn with soft grey light, minimal and quiet",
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