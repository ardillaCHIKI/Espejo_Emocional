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

Para que las imágenes sean variadas (no siempre paisajes), en cada petición
se elige al azar un TIPO DE ESCENA (un animal, un objeto, algo surrealista,
un paisaje...) y un ESTILO ARTÍSTICO (fotografía, óleo...).

Personas en las imágenes:
  - En "enfadado" y "asqueado" se admiten a medias (manos, siluetas o de
    espaldas, nunca caras de cerca), porque a veces ayudan a transmitirlas.
  - En el resto de emociones no se incluyen: la IA de texto tiene prohibido
    ponerlas y, si aun así escribe alguna, un filtro descarta el prompt y
    pide otro.

Para que la imagen transmita la emoción correcta:
  - a la IA de texto se le dan "pistas visuales" de cada emoción
    (por ejemplo, para "enfadado": fuego, objetos rotos, rojo y negro...);
  - al prompt final se le añaden delante unas palabras clave de la emoción
    ("furious, raging, aggressive, ..."), porque el modelo de imágenes da
    más importancia a lo que va primero.

Si Ollama no está abierto o falla, se usa una escena de reserva (definida en
emociones.py) para que la aplicación nunca se quede bloqueada.

Prueba sin cámara (desde la carpeta raíz del proyecto):
    python -m espejo.generador_prompt
"""

import random
import re
from dataclasses import dataclass

import ollama

from espejo import config
from espejo.emociones import (
    EMOCIONES_EN,
    ESCENAS_RESERVA,
    ESTILOS_ARTISTICOS,
    EMOCIONES_CON_PERSONAS,
    INTENSIDAD_EN,
    NORMA_PERSONAS_PARCIALES,
    NORMA_SIN_PERSONAS,
    PALABRAS_CLAVE,
    PALABRAS_PERSONAS,
    PISTAS_VISUALES,
    TIPO_ESCENA_CON_PERSONAS,
    TIPOS_DE_ESCENA,
)

# Instrucciones fijas que recibe la IA de texto antes de cada petición.
# Están en inglés porque el prompt tiene que salir en inglés.
INSTRUCCIONES = (
    "You write prompts for an AI image generator. "
    "The user gives you an emotion, its intensity, a type of scene, an art style "
    "and some visual cues. "
    "Describe ONE scene of that type that makes the viewer clearly feel THAT "
    "emotion, not a different one, with that intensity. Show a clear main "
    "subject doing something (an action or a small story), not just a view. "
    "Use the visual cues and end with the art style. "
    "Rules: write in English; one single line; between {minimo} and {maximo} words; "
    "comma-separated visual details, the main subject first; "
    "follow the rule about people that the user gives you; "
    "never close-up human faces; no written text; "
    "no corpses, wounds or extreme gore; "
    "no explanations, no quotes, no introduction."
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
        escena = _pedir_a_la_ia(emocion, nivel)
        return PromptGenerado(texto=_con_palabras_clave(emocion, escena), origen="ia")
    except (ConnectionError, ollama.ResponseError) as error:
        # ConnectionError: Ollama no está abierto.
        # ResponseError: el modelo no está descargado o la respuesta no sirve.
        escena = _prompt_de_reserva(emocion, nivel)
        return PromptGenerado(
            texto=_con_palabras_clave(emocion, escena),
            origen="reserva",
            aviso=str(error),
        )


def _con_palabras_clave(emocion, escena):
    """Pone delante de la escena las palabras clave de la emoción."""
    return f"{PALABRAS_CLAVE[emocion]}, {escena}"


def _pedir_a_la_ia(emocion, nivel):
    """
    Le pide el prompt al modelo de lenguaje a través de Ollama.

    En las emociones que no admiten personas, si el prompt las menciona se
    descarta y se pide otro, hasta config.INTENTOS_SIN_PERSONAS veces. Si
    todos fallan, se lanza un error y generar_prompt() usa la escena de reserva.
    """
    permite_personas = emocion in EMOCIONES_CON_PERSONAS
    tipos = TIPOS_DE_ESCENA + ([TIPO_ESCENA_CON_PERSONAS] if permite_personas else [])
    norma = NORMA_PERSONAS_PARCIALES if permite_personas else NORMA_SIN_PERSONAS

    # Longitud que se le pide a la IA de texto (ver config.py).
    minimo, maximo = config.PALABRAS_PROMPT
    instrucciones = INSTRUCCIONES.format(minimo=minimo, maximo=maximo)

    for _ in range(config.INTENTOS_SIN_PERSONAS):
        # Se eligen al azar el tipo de escena y el estilo: así cada imagen es
        # distinta (un animal, unos objetos, una escena surrealista, un paisaje...).
        mensaje = (
            f"Emotion: {EMOCIONES_EN[emocion]}. "
            f"Intensity: {INTENSIDAD_EN[nivel]}. "
            f"Type of scene: {random.choice(tipos)}. "
            f"Art style: {random.choice(ESTILOS_ARTISTICOS)}. "
            f"Visual cues: {PISTAS_VISUALES[emocion]}. "
            f"Rule about people: {norma}."
        )

        respuesta = ollama.chat(
            model=config.MODELO_TEXTO,
            messages=[
                {"role": "system", "content": instrucciones},
                {"role": "user", "content": mensaje},
            ],
            options={"temperature": config.TEMPERATURA_TEXTO},
        )

        texto = _limpiar(respuesta["message"]["content"])
        if texto and (permite_personas or not menciona_personas(texto)):
            return texto

    raise ollama.ResponseError(
        "La IA de texto no ha dado un prompt válido (vacío o con personas)."
    )


def menciona_personas(texto):
    """Devuelve True si el texto contiene alguna palabra que indique personas."""
    palabras = re.findall(r"[a-z]+", texto.lower())
    return any(palabra in PALABRAS_PERSONAS for palabra in palabras)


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
    return " ".join(palabras[:config.MAX_PALABRAS_PROMPT]).rstrip(" ,.;")


def _prompt_de_reserva(emocion, nivel):
    """Prompt preparado de antemano, para cuando la IA de texto no responde."""
    return (
        f"{ESCENAS_RESERVA[emocion]}, {INTENSIDAD_EN[nivel]} intensity, "
        f"{random.choice(ESTILOS_ARTISTICOS)}, highly detailed"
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