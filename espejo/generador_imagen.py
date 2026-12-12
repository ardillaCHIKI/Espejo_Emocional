"""
generador_imagen.py - IA 3: DEL PROMPT A LA IMAGEN
==================================================

Qué hace:
    Convierte el PROMPT (texto) en una IMAGEN nueva de 1024 x 1024 píxeles.

Qué IA usa:
    FLUX.1 [schnell], de Black Forest Labs: un modelo de DIFUSIÓN muy grande
    (12.000 millones de parámetros). Es demasiado grande para un ordenador
    sin tarjeta gráfica potente, así que se usa por internet a través de
    Cloudflare Workers AI, que tiene un uso gratuito diario.

    Cómo funciona un modelo de difusión: empieza con una imagen de puro ruido
    (como la "nieve" de una tele antigua) y, guiado por el prompt, va quitando
    ruido paso a paso hasta que aparece una imagen que encaja con el texto.
    Como el ruido inicial es aleatorio, cada imagen es única.

Privacidad y seguridad:
    - Solo se envía el PROMPT (texto). Las fotos de la cámara nunca salen del ordenador.
    - Las claves de Cloudflare NO están en el código: se leen del fichero .env,
      que está en el .gitignore y no se sube a GitHub.

Qué contiene:
    - ErrorImagen:            error propio con el motivo del fallo.
    - ImagenGenerada:         la imagen y datos de cómo se creó.
    - claves_configuradas():  comprueba que el .env tiene las claves.
    - generar_imagen():       la función principal.
    - pedir_a_flux(), guardar_imagen()

Quién lo usa:
    orquestador.py (y interfaz.py, para avisar si faltan las claves)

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

# Lee el fichero .env y guarda sus claves como variables de entorno.
load_dotenv()

# Dirección de la API de Cloudflare. {cuenta} y {modelo} se rellenan después.
URL_CLOUDFLARE = "https://api.cloudflare.com/client/v4/accounts/{cuenta}/ai/run/{modelo}"


class ErrorImagen(Exception):
    """Error propio para cuando no se puede generar la imagen."""


@dataclass
class ImagenGenerada:
    """La imagen creada por la IA y datos de cómo se creó."""

    imagen: Image.Image  # la imagen (de la librería Pillow), en RGB
    prompt: str          # el texto con el que se ha generado
    segundos: float      # cuánto ha tardado
    ruta: str = ""       # dónde se ha guardado ("" si no se guarda)


def claves_configuradas():
    """True si el fichero .env tiene las dos claves de Cloudflare."""
    cuenta = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    token = os.getenv("CLOUDFLARE_API_TOKEN")
    return bool(cuenta and token)


def generar_imagen(prompt, nombre="imagen"):
    """
    Crea una imagen a partir del prompt y devuelve un ImagenGenerada.
    'nombre' se usa en el nombre del fichero guardado (por ejemplo, "happy").
    Si algo falla, lanza un ErrorImagen con el motivo.
    """
    inicio = time.perf_counter()  # cronómetro
    imagen = pedir_a_flux(prompt)
    segundos = time.perf_counter() - inicio

    ruta = ""
    if config.GUARDAR_IMAGENES:
        ruta = guardar_imagen(imagen, nombre)

    return ImagenGenerada(imagen=imagen, prompt=prompt, segundos=segundos, ruta=ruta)


def pedir_a_flux(prompt):
    """Envía el prompt a FLUX (en Cloudflare) y devuelve la imagen que recibe."""
    if not claves_configuradas():
        raise ErrorImagen("Faltan las claves de Cloudflare en el fichero .env.")

    # 1. Preparar la petición.
    url = URL_CLOUDFLARE.format(cuenta=os.getenv("CLOUDFLARE_ACCOUNT_ID"),
                                modelo=config.MODELO_FLUX)
    cabeceras = {"Authorization": f"Bearer {os.getenv('CLOUDFLARE_API_TOKEN')}"}  # la "llave"
    datos = {"prompt": prompt, "steps": config.PASOS_FLUX}

    # 2. Enviarla por internet (POST) y esperar la respuesta.
    try:
        respuesta = requests.post(url, headers=cabeceras, json=datos,
                                  timeout=config.TIEMPO_MAXIMO_FLUX)
    except requests.RequestException as error:
        # Sin internet, tiempo agotado...
        raise ErrorImagen(f"No se pudo conectar con Cloudflare: {error}") from error

    # 3. Comprobar que ha ido bien (200 = correcto; 401 = clave mala; 429 = límite diario...).
    if respuesta.status_code != 200:
        raise ErrorImagen(f"Cloudflare ha respondido con el error {respuesta.status_code}: "
                          f"{respuesta.text[:200]}")

    # 4. La imagen llega como texto en Base64 (una forma de enviar bytes como texto).
    imagen_base64 = respuesta.json().get("result", {}).get("image")
    if not imagen_base64:
        raise ErrorImagen("Cloudflare no ha devuelto ninguna imagen.")

    # 5. Base64 -> bytes -> imagen de Pillow.
    bytes_imagen = base64.b64decode(imagen_base64)
    return Image.open(io.BytesIO(bytes_imagen)).convert("RGB")


def guardar_imagen(imagen, nombre):
    """Guarda la imagen en la carpeta 'salidas' con la fecha y la hora en el nombre."""
    carpeta = Path(config.CARPETA_SALIDAS)
    carpeta.mkdir(exist_ok=True)  # la crea si no existe

    fecha_hora = time.strftime("%Y%m%d_%H%M%S")  # ej.: 20261212_173005
    ruta = carpeta / f"{fecha_hora}_{nombre}.png"
    imagen.save(ruta)
    return str(ruta)


# ===========================================================================
# PRUEBA: genera una imagen con un prompt de ejemplo, sin usar la cámara.
# (Solo se ejecuta al lanzar este fichero directamente, no al importarlo.)
# ===========================================================================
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
        ancho, alto = resultado.imagen.size
        print(f"Imagen generada en {resultado.segundos:.1f} s ({ancho} x {alto} píxeles).")
        if resultado.ruta:
            print(f"Guardada en: {resultado.ruta}")
        resultado.imagen.show()  # la abre con el visor de imágenes del sistema