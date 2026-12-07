"""
generador_prompt.py
-------------------
Módulo que convierte una emoción en un PROMPT: el texto que describe la
imagen que después dibujará la IA de imágenes.

Usa una IA de texto (un modelo de lenguaje, LLM) que se ejecuta en el propio
ordenador con Ollama. Le damos unas instrucciones fijas y la emoción
detectada, y nos devuelve la descripción de una escena que transmite esa
emoción con esa intensidad.

Todas las emociones generan prompt, también "neutral", que se interpreta
como calma y equilibrio.

Si Ollama no está abierto o falla, se usa una escena de reserva (definida en
emociones.py) para que la aplicación nunca se quede bloqueada.

Prueba sin cámara (desde la carpeta raíz del proyecto):
    python -m espejo.generador_prompt
"""

from dataclasses import dataclass

import ollama

from espejo import config
from espejo.emociones import EMOCIONES_EN, ESCENAS_RESERVA, INTENSIDAD_EN

# Instrucciones fijas que recibe la IA de texto antes de cada petición.
# Están en inglés porque el prompt tiene que salir en inglés.
INSTRUCCIONES = (
    "You write prompts for an AI image generator. "
    "The user gives you an emotion and its intensity. "
    "Describe ONE scene (a landscape, a place, an object or a situation) that "
    "makes the viewer feel that emotion with that intensity. "
    "Rules: write in English; one single line; between 25 and 45 words; "
    "comma-separated visual details (subject, setting, lighting, colors, style); "
    "do not include faces or written text; keep it suitable for all audiences "
    "(no gore, corpses, blood or violence); no explanations, no quotes, "
    "no introduction."
)


@dataclass
class PromptGenerado:
    """El prompt y de dónde ha salido."""

    texto: str          # el prompt, en inglés
    origen: str         # "ia" si lo ha escrito el LLM, "reserva" si no
    aviso: str = ""     # motivo por el que se usó la reserva (vacío si no)


def generar_prompt(emocion, nivel):
    """
    Genera el prompt para una emoción y un nivel de intensidad.

    Ejemplo: generar_prompt("happy", "muy")
    Los valores son los del ResultadoEmocion del detector.
    """
    try:
        return PromptGenerado(texto=_pedir_a_la_ia(emocion, nivel), origen="ia")
    except (ConnectionError, ollama.ResponseError) as error:
        # ConnectionError: Ollama no está abierto.
        # ResponseError: el modelo no está descargado o la respuesta no sirve.
        return PromptGenerado(
            texto=_prompt_de_reserva(emocion, nivel),
            origen="reserva",
            aviso=str(error),
        )


def _pedir_a_la_ia(emocion, nivel):
    """Le pide el prompt al modelo de lenguaje a través de Ollama."""
    mensaje = f"Emotion: {EMOCIONES_EN[emocion]}. Intensity: {INTENSIDAD_EN[nivel]}."

    respuesta = ollama.chat(
        model=config.MODELO_TEXTO,
        messages=[
            {"role": "system", "content": INSTRUCCIONES},
            {"role": "user", "content": mensaje},
        ],
        options={"temperature": config.TEMPERATURA_TEXTO},
    )

    texto = _limpiar(respuesta["message"]["content"])
    if not texto:
        raise ollama.ResponseError("La IA de texto ha devuelto una respuesta vacía.")
    return texto


def _limpiar(texto):
    """
    Deja el prompt listo para la IA de imágenes: en una sola línea, sin
    comillas ni frases de introducción ("Here is your prompt:") y sin pasarse
    de la longitud máxima.
    """
    lineas = [linea.strip() for linea in texto.splitlines() if linea.strip()]
    # Se descartan las líneas de introducción, que suelen acabar en ":".
    lineas = [linea for linea in lineas if not linea.endswith(":")]
    if not lineas:
        return ""

    prompt = lineas[0]
    if prompt.lower().startswith("prompt:"):
        prompt = prompt[len("prompt:"):]
    prompt = prompt.strip(" \"'")

    palabras = prompt.split()
    return " ".join(palabras[:config.MAX_PALABRAS_PROMPT])


def _prompt_de_reserva(emocion, nivel):
    """Prompt preparado de antemano, para cuando la IA de texto no responde."""
    return (
        f"{ESCENAS_RESERVA[emocion]}, {INTENSIDAD_EN[nivel]} feeling of "
        f"{EMOCIONES_EN[emocion]}, highly detailed, cinematic lighting"
    )


# ---------------------------------------------------------------------------
# Prueba del módulo: genera un prompt para cada emoción, sin usar la cámara.
# Solo se ejecuta al lanzar este fichero directamente, no al importarlo.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from espejo.emociones import traducir

    print(f"Generando prompts con el modelo '{config.MODELO_TEXTO}'...")
    print("(la primera petición tarda más porque Ollama carga el modelo)\n")

    pruebas = [(emocion, "bastante") for emocion in EMOCIONES_EN]
    pruebas += [("happy", "un poco"), ("happy", "muy")]  # para comparar intensidades

    for emocion, nivel in pruebas:
        resultado = generar_prompt(emocion, nivel)
        print(f"[{traducir(emocion)} - {nivel}] ({resultado.origen})")
        print(f"  {resultado.texto}")
        if resultado.aviso:
            print(f"  Aviso: {resultado.aviso}")
        print()