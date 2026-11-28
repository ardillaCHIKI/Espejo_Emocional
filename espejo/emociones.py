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


def traducir(emocion):
    """Devuelve la emoción en español. Ejemplo: 'happy' -> 'feliz'."""
    return EMOCIONES.get(emocion, emocion)


def nivel_intensidad(porcentaje):
    """Convierte un porcentaje (0-100) en un nivel. Ejemplo: 95 -> 'muy'."""
    for limite, nivel in NIVELES_INTENSIDAD:
        if porcentaje <= limite:
            return nivel
    return NIVELES_INTENSIDAD[-1][1]