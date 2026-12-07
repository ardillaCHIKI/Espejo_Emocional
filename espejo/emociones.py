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
    "angry": "a volcano erupting under a stormy red sky, lightning, dramatic contrast",
    "surprise": "colorful fireworks bursting over a night sky, sparkling lights",
    "fear": "a dark misty forest at night, twisted trees, cold moonlight",
    "disgust": "a murky swamp with rotting plants, sickly green tones",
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