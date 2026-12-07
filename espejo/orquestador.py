"""
orquestador.py
--------------
El "director de orquesta" del proyecto: une todos los pasos en orden.
Los demás módulos hacen cada uno una sola cosa; este decide el orden.

De momento hace el camino de la CARA al PROMPT:

    cámara (ráfaga de fotos) -> detector de emociones -> generador de prompt

Más adelante se añadirá el último paso: prompt -> imagen.

Prueba en la consola (desde la carpeta raíz del proyecto):
    python -m espejo.orquestador
"""

from dataclasses import dataclass

from espejo.camara import capturar_fotos
from espejo.detector_emociones import (
    ResultadoEmocion,
    cargar_modelo,
    detectar_emocion_promediada,
)
from espejo.generador_prompt import PromptGenerado, generar_prompt


@dataclass
class ResultadoEspejo:
    """Todo lo que produce una pasada del espejo."""

    emocion: ResultadoEmocion   # qué emoción se ha detectado y con qué intensidad
    prompt: PromptGenerado      # el texto para la IA de imágenes


def preparar():
    """
    Carga los modelos al arrancar la aplicación, para que la espera de la
    primera vez no ocurra al hacer la primera foto.
    """
    cargar_modelo()


def de_cara_a_prompt():
    """
    Hace una ráfaga de fotos, detecta la emoción (media de todas las fotos)
    y genera el prompt.

    Devuelve un ResultadoEspejo, o None si no se ha detectado ninguna cara.
    """
    fotos = capturar_fotos()

    emocion = detectar_emocion_promediada(fotos)
    if emocion is None:
        return None

    prompt = generar_prompt(emocion.emocion, emocion.nivel)
    return ResultadoEspejo(emocion=emocion, prompt=prompt)


# ---------------------------------------------------------------------------
# Prueba del módulo en la consola: de la cara al prompt, sin interfaz.
# Solo se ejecuta al lanzar este fichero directamente, no al importarlo.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from espejo.camara import CamaraError

    print("Cargando los modelos...")
    preparar()

    while True:
        orden = input("\nPon una cara y pulsa Enter para capturar ('q' para salir): ")
        if orden.strip().lower() == "q":
            break

        try:
            resultado = de_cara_a_prompt()
        except CamaraError as error:
            print(f"Error de cámara: {error}")
            break

        if resultado is None:
            print("No se ha detectado ninguna cara. Colócate delante de la cámara.")
            continue

        emocion = resultado.emocion
        print(f"Emoción: {emocion.emocion_es} ({emocion.intensidad:.0f} %, {emocion.nivel})")
        print(f"Prompt ({resultado.prompt.origen}): {resultado.prompt.texto}")
        if resultado.prompt.aviso:
            print(f"Aviso: {resultado.prompt.aviso}")