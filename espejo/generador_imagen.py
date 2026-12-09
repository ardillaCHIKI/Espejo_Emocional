"""
generador_imagen.py
-------------------
Módulo que convierte un PROMPT en una IMAGEN nueva, usando una IA de
imágenes (un modelo de difusión) que se ejecuta en el propio ordenador.

Usa la librería diffusers (de Hugging Face) con el modelo SD-Turbo, una
versión rápida de Stable Diffusion que genera la imagen en un solo paso.

Cómo funciona un modelo de difusión, en resumen: empieza con una imagen de
puro ruido (como la "nieve" de una tele antigua) y, guiado por el texto del
prompt, va quitando ese ruido hasta que aparece una imagen que encaja con
el texto. Como el ruido del principio es aleatorio, cada imagen es única,
aunque el prompt sea el mismo.

La primera vez se descarga el modelo de internet (unos pocos GB) y se guarda
en la caché de Hugging Face; las siguientes veces se carga desde el disco.

Prueba sin cámara (desde la carpeta raíz del proyecto):
    python -m espejo.generador_imagen
"""

import time
from dataclasses import dataclass
from pathlib import Path

import torch
from diffusers import AutoPipelineForText2Image
from diffusers.utils import logging as registro_diffusers
from transformers.utils import logging as registro_transformers

from espejo import config

# Oculta los avisos técnicos de diffusers y transformers en la terminal
# (solo se mostrarán los errores de verdad).
registro_diffusers.set_verbosity_error()
registro_transformers.set_verbosity_error()

# El modelo tarda en cargarse, así que se carga una sola vez y se guarda aquí
# para reutilizarlo en todas las imágenes (None = todavía no se ha cargado).
_modelo = None


@dataclass
class ImagenGenerada:
    """La imagen creada por la IA y datos sobre cómo se creó."""

    imagen: object      # imagen de la librería Pillow (PIL.Image), en RGB
    prompt: str         # el texto con el que se generó
    segundos: float     # cuánto ha tardado la generación
    ruta: str = ""      # dónde se ha guardado ("" si no se guarda)


def elegir_dispositivo():
    """Decide si se usa la tarjeta gráfica ("cuda") o el procesador ("cpu")."""
    if config.DISPOSITIVO_IMAGEN == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return config.DISPOSITIVO_IMAGEN


def cargar_modelo():
    """
    Carga el modelo de imágenes en memoria (solo la primera vez).
    Llamándola al arrancar la aplicación, la espera ocurre al principio.
    """
    global _modelo
    if _modelo is not None:
        return _modelo

    dispositivo = elegir_dispositivo()

    if dispositivo == "cuda":
        # En la tarjeta gráfica se usan números de media precisión (float16):
        # ocupan la mitad de memoria y el resultado es prácticamente igual.
        modelo = AutoPipelineForText2Image.from_pretrained(
            config.MODELO_IMAGEN, torch_dtype=torch.float16, variant="fp16"
        )
        # Solo sube a la tarjeta gráfica la parte del modelo que está usando
        # en cada momento. Gasta mucha menos memoria de la gráfica.
        modelo.enable_model_cpu_offload()
    else:
        # El procesador trabaja mejor con precisión normal (float32).
        modelo = AutoPipelineForText2Image.from_pretrained(
            config.MODELO_IMAGEN, torch_dtype=torch.float32, variant="fp16"
        )
        modelo = modelo.to("cpu")

    modelo.set_progress_bar_config(disable=True)  # sin barra de progreso en la terminal
    _modelo = modelo
    return _modelo


def generar_imagen(prompt, nombre="imagen"):
    """
    Genera una imagen nueva a partir del prompt y devuelve un ImagenGenerada.
    'nombre' se usa en el nombre del fichero si la imagen se guarda.
    """
    modelo = cargar_modelo()

    inicio = time.perf_counter()
    imagen = modelo(
        prompt=prompt,
        num_inference_steps=config.PASOS_IMAGEN,
        guidance_scale=0.0,  # SD-Turbo se entrenó sin "guía", hay que desactivarla
        width=config.TAMANO_IMAGEN,
        height=config.TAMANO_IMAGEN,
    ).images[0]
    segundos = time.perf_counter() - inicio

    ruta = guardar_imagen(imagen, nombre) if config.GUARDAR_IMAGENES else ""
    return ImagenGenerada(imagen=imagen, prompt=prompt, segundos=segundos, ruta=ruta)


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
        "a sunlit field of wildflowers at golden hour, warm vibrant colors, "
        "soft clouds, highly detailed, cinematic lighting"
    )

    print(f"Dispositivo: {elegir_dispositivo()}")
    print(f"Cargando el modelo '{config.MODELO_IMAGEN}' "
          "(la primera vez lo descarga y tarda)...")
    cargar_modelo()

    print("Generando la imagen...")
    resultado = generar_imagen(PROMPT_DE_PRUEBA, nombre="prueba")

    print(f"Imagen generada en {resultado.segundos:.1f} segundos.")
    if resultado.ruta:
        print(f"Guardada en: {resultado.ruta}")
    resultado.imagen.show()  # la abre con el visor de imágenes del sistema