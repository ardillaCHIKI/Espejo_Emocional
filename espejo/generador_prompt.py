"""
generador_prompt.py - IA 2: DE LA EMOCIÓN AL PROMPT
===================================================

Qué hace:
    Convierte una emoción (por ejemplo, "muy feliz") en un PROMPT: el texto
    en inglés que describe la imagen que después dibujará la IA de imágenes.

Cómo funciona:
    Usa una IA de texto (un modelo de lenguaje o LLM, llama3.2) que se ejecuta
    en el propio ordenador con Ollama. En cada petición se le envía:
        - unas INSTRUCCIONES fijas (qué tiene que escribir y cómo),
        - la emoción y su intensidad,
        - un tipo de escena y un estilo artístico elegidos AL AZAR
          (así cada imagen es distinta: un animal, un objeto, un paisaje...),
        - unas pistas visuales de la emoción,
        - la norma sobre personas.

    Después:
        1. Se LIMPIA la respuesta (una sola línea, sin comillas, sin pasarse de largo).
        2. Si la emoción no admite personas y el texto las menciona, se descarta
           y se pide otro (hasta config.INTENTOS_SIN_PERSONAS veces).
        3. Se ponen delante las PALABRAS CLAVE de la emoción, porque la IA de
           imágenes da más importancia a lo que lee primero.

    Si Ollama está cerrado o falla, se usa una escena de RESERVA (emociones.py),
    para que la aplicación nunca se quede bloqueada.

Qué contiene:
    - PromptGenerado:      el prompt y si lo ha escrito la IA o es de reserva.
    - generar_prompt():    la función principal.
    - pedir_a_la_ia(), limpiar(), menciona_personas(), prompt_de_reserva()

Quién lo usa:
    orquestador.py

Prueba sin cámara (desde la carpeta raíz del proyecto):
    python -m espejo.generador_prompt
"""

import random
import re
from dataclasses import dataclass

import ollama

from espejo import config
from espejo.emociones import (
    EMOCIONES_CON_PERSONAS,
    EMOCIONES_EN,
    ESCENAS_RESERVA,
    ESTILOS_ARTISTICOS,
    INTENSIDAD_EN,
    NORMA_PERSONAS_PARCIALES,
    NORMA_SIN_PERSONAS,
    PALABRAS_CLAVE,
    PALABRAS_PERSONAS,
    PISTAS_VISUALES,
    TIPO_ESCENA_CON_PERSONAS,
    TIPOS_DE_ESCENA,
)

# Instrucciones fijas para la IA de texto (el mensaje de "sistema").
# {minimo} y {maximo} se sustituyen por los números de config.PALABRAS_PROMPT.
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

    texto: str       # el prompt, en inglés
    origen: str      # "ia" si lo ha escrito la IA de texto, "reserva" si no
    aviso: str = ""  # por qué se ha usado la reserva (vacío si no)


def generar_prompt(emocion, nivel):
    """
    Genera el prompt para una emoción y un nivel de intensidad.
    Ejemplo: generar_prompt("happy", "muy")
    """
    palabras_clave = PALABRAS_CLAVE[emocion]

    try:
        escena = pedir_a_la_ia(emocion, nivel)
        return PromptGenerado(texto=f"{palabras_clave}, {escena}", origen="ia")

    except (ConnectionError, ollama.ResponseError) as error:
        # ConnectionError: Ollama no está abierto.
        # ResponseError:   el modelo no está descargado o no ha dado un prompt válido.
        escena = prompt_de_reserva(emocion, nivel)
        return PromptGenerado(texto=f"{palabras_clave}, {escena}",
                              origen="reserva", aviso=str(error))


def pedir_a_la_ia(emocion, nivel):
    """
    Le pide la descripción de la escena a la IA de texto (Ollama).
    Si la emoción no admite personas y la IA las pone, lo vuelve a intentar.
    """
    # 1. Preparar la norma sobre personas según la emoción.
    admite_personas = emocion in EMOCIONES_CON_PERSONAS
    if admite_personas:
        tipos_de_escena = TIPOS_DE_ESCENA + [TIPO_ESCENA_CON_PERSONAS]
        norma = NORMA_PERSONAS_PARCIALES
    else:
        tipos_de_escena = TIPOS_DE_ESCENA
        norma = NORMA_SIN_PERSONAS

    # 2. Rellenar las instrucciones con la longitud que queremos.
    minimo, maximo = config.PALABRAS_PROMPT
    instrucciones = INSTRUCCIONES.format(minimo=minimo, maximo=maximo)

    # 3. Pedir el prompt (varios intentos por si mete personas donde no debe).
    for _ in range(config.INTENTOS_SIN_PERSONAS):
        mensaje = (
            f"Emotion: {EMOCIONES_EN[emocion]}. "
            f"Intensity: {INTENSIDAD_EN[nivel]}. "
            f"Type of scene: {random.choice(tipos_de_escena)}. "
            f"Art style: {random.choice(ESTILOS_ARTISTICOS)}. "
            f"Visual cues: {PISTAS_VISUALES[emocion]}. "
            f"Rule about people: {norma}."
        )

        respuesta = ollama.chat(
            model=config.MODELO_TEXTO,
            messages=[
                {"role": "system", "content": instrucciones},  # cómo debe comportarse
                {"role": "user", "content": mensaje},          # qué le pedimos ahora
            ],
            options={"temperature": config.TEMPERATURA_TEXTO},
        )
        texto = limpiar(respuesta["message"]["content"])

        if not texto:
            continue  # respuesta vacía: otro intento
        if admite_personas or not menciona_personas(texto):
            return texto  # prompt válido

    # Ningún intento ha servido: generar_prompt() usará la escena de reserva.
    raise ollama.ResponseError("La IA de texto no ha dado un prompt válido (vacío o con personas).")


def limpiar(texto):
    """
    Deja la respuesta de la IA lista para usarla como prompt:
    una sola línea, sin "Here is your prompt:", sin comillas y sin pasarse de largo.
    """
    # Se quitan las líneas vacías y las de introducción (las que acaban en ":").
    lineas = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if linea and not linea.endswith(":"):
            lineas.append(linea)
    if not lineas:
        return ""

    prompt = lineas[0]  # nos quedamos con la primera línea útil
    if prompt.lower().startswith("prompt:"):
        prompt = prompt[len("prompt:"):]
    prompt = prompt.strip(" \"'")  # quita espacios y comillas de los extremos

    # Corte de seguridad por si la IA ha escrito demasiado.
    palabras = prompt.split()[:config.MAX_PALABRAS_PROMPT]
    return " ".join(palabras).rstrip(" ,.;")


def menciona_personas(texto):
    """True si el texto contiene alguna palabra de PALABRAS_PERSONAS."""
    palabras = re.findall(r"[a-z]+", texto.lower())  # separa el texto en palabras
    return any(palabra in PALABRAS_PERSONAS for palabra in palabras)


def prompt_de_reserva(emocion, nivel):
    """Escena preparada de antemano, para cuando la IA de texto no responde."""
    estilo = random.choice(ESTILOS_ARTISTICOS)
    return f"{ESCENAS_RESERVA[emocion]}, {INTENSIDAD_EN[nivel]} intensity, {estilo}, highly detailed"


# ===========================================================================
# PRUEBA: genera un prompt para cada emoción, sin usar la cámara.
# (Solo se ejecuta al lanzar este fichero directamente, no al importarlo.)
# ===========================================================================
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