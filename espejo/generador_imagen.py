"""
generador_imagen.py
-------------------
Módulo que convierte un PROMPT en una IMAGEN nueva, usando la IA de imágenes
FLUX.1 [schnell], de Black Forest Labs: un modelo muy grande y avanzado
(12.000 millones de parámetros) que entiende prompts largos y crea escenas
complejas y detalladas, a 1024 x 1024 píxeles.

FLUX es demasiado grande para un ordenador sin tarjeta gráfica potente, así
que no se ejecuta en local: se usa por internet a través de Cloudflare
Workers AI, que tiene un uso gratuito diario. Solo se envía el PROMPT
(texto); las fotos de la cámara nunca salen del ordenador.

Cómo funciona un modelo de difusión como FLUX, en resumen: empieza con una
imagen de puro ruido (como la "nieve" de una tele antigua) y, guiado por el
prompt, va quitando ese ruido hasta que aparece una imagen que encaja con el
texto. Como el ruido del principio es aleatorio, cada imagen es única.

Las claves de Cloudflare NO se escriben en el código: se leen del fichero
.env, que está en el .gitignore y no se sube a GitHub.

Prueba sin cámara (desde la carpeta raíz del proyecto):
    python -m espejo.generador_imagen
"""

import base64
import io
import os
import time
from dataclasses import dataclass
from pathlib import Path

import requests
from dotenv import load_dotenv
from PIL import Image

from espejo import config

# Lee las claves del fichero .env y las deja como variables de entorno.
load_dotenv()

URL_CLOUDFLARE = "https://api.cloudflare.com/client/v4/accounts/{cuenta}/ai/run/{modelo}"


class ErrorImagen(Exception):
    """Error propio para cuando no se puede generar la imagen."""


@dataclass
class ImagenGenerada:
    """La imagen creada por la IA y datos sobre cómo se creó."""

    imagen: object      # imagen de la librería Pillow (PIL.Image), en RGB
    prompt: str         # el texto con el que se generó
    segundos: float     # cuánto ha tardado la generación
    ruta: str = ""      # dónde se ha guardado ("" si no se guarda)


def claves_configuradas():
    """True si el fichero .env tiene las dos claves de Cloudflare."""
    return bool(os.getenv("CLOUDFLARE_ACCOUNT_ID") and os.getenv("CLOUDFLARE_API_TOKEN"))


def generar_imagen(prompt, nombre="imagen"):
    """
    Genera una imagen nueva a partir del prompt y devuelve un ImagenGenerada.
    'nombre' se usa en el nombre del fichero si la imagen se guarda.
    Si no se puede generar, lanza un ErrorImagen con el motivo.
    """
    inicio = time.perf_counter()
    imagen = _pedir_a_flux(prompt)
    segundos = time.perf_counter() - inicio

    ruta = guardar_imagen(imagen, nombre) if config.GUARDAR_IMAGENES else ""
    return ImagenGenerada(imagen=imagen, prompt=prompt, segundos=segundos, ruta=ruta)


def _pedir_a_flux(prompt):
    """Envía el prompt a FLUX (en Cloudflare) y devuelve la imagen recibida."""
    if not claves_configuradas():
        raise ErrorImagen("Faltan las claves de Cloudflare en el fichero .env.")

    url = URL_CLOUDFLARE.format(cuenta=os.getenv("CLOUDFLARE_ACCOUNT_ID"),
                                modelo=config.MODELO_FLUX)
    cabeceras = {"Authorization": f"Bearer {os.getenv('CLOUDFLARE_API_TOKEN')}"}
    datos_envio = {"prompt": prompt, "steps": config.PASOS_FLUX}

    try:
        respuesta = requests.post(url, headers=cabeceras, json=datos_envio,
                                  timeout=config.TIEMPO_MAXIMO_FLUX)
    except requests.RequestException as error:
        raise ErrorImagen(f"No se pudo conectar con Cloudflare: {error}") from error

    if respuesta.status_code != 200:
        raise ErrorImagen(f"Cloudflare ha respondido con el error {respuesta.status_code}: "
                          f"{respuesta.text[:200]}")

    # La imagen llega como texto en Base64 (una forma de enviar bytes como texto).
    imagen_base64 = respuesta.json().get("result", {}).get("image")
    if not imagen_base64:
        raise ErrorImagen("Cloudflare no ha devuelto ninguna imagen.")

    return Image.open(io.BytesIO(base64.b64decode(imagen_base64))).convert("RGB")


def guardar_imagen(imagen, nombre):
    """Guarda la imagen en la carpeta de salidas, con la fecha y la hora en el nombre."""
    carpeta = Path(config.CARPETA_SALIDAS)
    carpeta.mkdir(exist_ok=True)

    ruta = carpeta / f"{time.strftime('%Y%m%d_%H%M%S')}_{nombre}.png"
    imagen.save(ruta)
    return str(ruta)


# ---------------------------------------------------------------------------
# Prueba del módulo: genera una imagen a partir de un prompt de ejemplo.
# Solo se ejecuta al lanzar este fichero directamente, no al importarlo.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    PROMPT_DE_PRUEBA = (
        "joyful, cheerful, bright, a golden retriever leaping through a storm of "
        "colorful confetti at a garden birthday party, balloons tied to a wooden "
        "fence, a cake with lit candles on a table, warm afternoon sunlight, "
        "cinematic photograph, highly detailed"
    )

    print(f"Claves de Cloudflare configuradas: {'sí' if claves_configuradas() else 'NO'}")
    print("Generando la imagen con FLUX...")

    try:
        resultado = generar_imagen(PROMPT_DE_PRUEBA, nombre="prueba")
    except ErrorImagen as error:
        print(f"Error: {error}")
    else:
        print(f"Imagen generada en {resultado.segundos:.1f} s "
              f"({resultado.imagen.size[0]} x {resultado.imagen.size[1]} píxeles).")
        if resultado.ruta:
            print(f"Guardada en: {resultado.ruta}")
        resultado.imagen.show()  # la abre con el visor de imágenes del sistema