"""
orquestador.py - EL "DIRECTOR DE ORQUESTA"
==========================================

Qué hace:
    Une los pasos del proyecto en el orden correcto. Cada uno de los otros
    ficheros hace UNA cosa; este decide en qué orden se hacen:

        fotos de la cámara
            -> 1. detector_emociones  (IA 1: qué emoción hay en la cara)
            -> 2. generador_prompt    (IA 2: escribe el texto de la imagen)
            -> 3. generador_imagen    (IA 3: dibuja la imagen)

    Está separado en dos funciones (de_fotos_a_prompt y anadir_imagen) para
    que la web pueda enseñar la emoción y el prompt mientras se dibuja la imagen.

Qué contiene:
    - ResultadoEspejo:     lo que produce una pasada completa.
    - preparar():          carga el modelo de emociones al arrancar.
    - de_fotos_a_prompt(): pasos 1 y 2.
    - anadir_imagen():     paso 3.

Quién lo usa:
    interfaz.py

Prueba con ventanas de OpenCV, sin la web (desde la carpeta raíz del proyecto):
    python -m espejo.orquestador
"""

from dataclasses import dataclass

from espejo.detector_emociones import ResultadoEmocion, cargar_modelo, detectar_emocion_promediada
from espejo.generador_imagen import ImagenGenerada, generar_imagen
from espejo.generador_prompt import PromptGenerado, generar_prompt


@dataclass
class ResultadoEspejo:
    """Todo lo que produce una pasada del espejo."""

    emocion: ResultadoEmocion     # emoción detectada y su intensidad
    prompt: PromptGenerado        # texto para la IA de imágenes
    imagen: ImagenGenerada = None  # imagen creada (None hasta que se genera)


def preparar():
    """
    Carga el modelo de emociones al arrancar, para que la primera foto no
    tarde. La IA de imágenes (FLUX) no hay que cargarla: está en internet.
    """
    cargar_modelo()


def de_fotos_a_prompt(fotos):
    """
    Pasos 1 y 2: detecta la emoción (media de todas las fotos) y escribe el prompt.
    Devuelve un ResultadoEspejo, o None si no hay ninguna cara en las fotos.
    """
    emocion = detectar_emocion_promediada(fotos)
    if emocion is None:
        return None

    prompt = generar_prompt(emocion.emocion, emocion.nivel)
    return ResultadoEspejo(emocion=emocion, prompt=prompt)


def anadir_imagen(resultado):
    """Paso 3: genera la imagen a partir del prompt y la añade al resultado."""
    resultado.imagen = generar_imagen(resultado.prompt.texto, nombre=resultado.emocion.emocion)
    return resultado

