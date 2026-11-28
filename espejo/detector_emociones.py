"""
detector_emociones.py
---------------------
Módulo encargado de reconocer la emoción de una cara usando DeepFace.

Recibe una imagen (la foto de la cámara) y devuelve:
- la emoción dominante (por ejemplo, "feliz"),
- su intensidad (por ejemplo, 95 %),
- dónde está la cara en la imagen.

DeepFace es una librería con modelos de IA ya entrenados para analizar caras.
Primero localiza la cara en la imagen (con el detector elegido en config.py)
y después clasifica su expresión en 7 emociones, cada una con un porcentaje.

Prueba en vivo con la webcam (desde la carpeta raíz del proyecto):
    python -m espejo.detector_emociones
"""

import os
from dataclasses import dataclass

# Oculta los mensajes técnicos de TensorFlow (la librería que usa DeepFace).
# Tiene que ir ANTES de importar DeepFace para que tenga efecto.
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np
from deepface import DeepFace

from espejo import config
from espejo.emociones import nivel_intensidad, traducir


@dataclass
class ResultadoEmocion:
    """Todo lo que sabemos de la emoción detectada en una cara."""

    emocion: str             # etiqueta original de DeepFace, ej. "happy"
    emocion_es: str          # traducida, ej. "feliz"
    intensidad: float        # porcentaje de la emoción dominante (0-100)
    nivel: str               # "un poco", "bastante" o "muy"
    fiable: bool             # True si la intensidad supera el mínimo de config.py
    puntuaciones: dict       # porcentaje de cada una de las 7 emociones
    region: tuple            # posición de la cara: (x, y, ancho, alto)


def cargar_modelo():
    """
    Carga el modelo de emociones en memoria.

    La primera vez que se usa DeepFace descarga el modelo de internet y lo
    carga, lo que tarda unos segundos. Llamando a esta función al arrancar,
    ese tiempo de espera ocurre al principio y no al hacer la primera foto.
    """
    imagen_vacia = np.zeros((100, 100, 3), dtype=np.uint8)
    DeepFace.analyze(
        img_path=imagen_vacia,
        actions=["emotion"],
        detector_backend=config.DETECTOR_CARAS,
        enforce_detection=False,
        silent=True,
    )


def detectar_emocion(fotograma):
    """
    Analiza una imagen (formato BGR de OpenCV) y devuelve un ResultadoEmocion.
    Si no hay ninguna cara en la imagen, devuelve None.
    """
    try:
        caras = DeepFace.analyze(
            img_path=fotograma,
            actions=["emotion"],
            detector_backend=config.DETECTOR_CARAS,
            enforce_detection=True,  # si no hay cara, DeepFace lanza un error
            silent=True,
        )
    except ValueError:
        # DeepFace lanza un ValueError cuando no encuentra ninguna cara.
        return None

    # Descartamos detecciones dudosas (cosas que el detector cree que son caras).
    caras = [c for c in caras if c.get("face_confidence", 0) >= config.UMBRAL_CONFIANZA_CARA]
    if not caras:
        return None

    # Si hay varias personas, nos quedamos con la cara más grande (la más cercana).
    cara = max(caras, key=lambda c: c["region"]["w"] * c["region"]["h"])

    emocion = cara["dominant_emotion"]
    intensidad = float(cara["emotion"][emocion])
    region = cara["region"]

    return ResultadoEmocion(
        emocion=emocion,
        emocion_es=traducir(emocion),
        intensidad=intensidad,
        nivel=nivel_intensidad(intensidad),
        fiable=intensidad >= config.UMBRAL_EMOCION_FIABLE,
        puntuaciones={nombre: float(valor) for nombre, valor in cara["emotion"].items()},
        region=(region["x"], region["y"], region["w"], region["h"]),
    )


# ---------------------------------------------------------------------------
# Prueba del módulo: webcam en directo con la cara recuadrada y su emoción.
# Solo se ejecuta al lanzar este fichero directamente, no al importarlo.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import cv2

    from espejo.camara import Camara, CamaraError

    VERDE = (80, 200, 120)
    NARANJA = (91, 138, 255)
    BLANCO = (238, 243, 246)

    def dibujar_resultado(imagen, resultado):
        """Dibuja el recuadro de la cara, la emoción y una barra por emoción."""
        if resultado is None:
            cv2.putText(imagen, "Sin cara detectada", (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, NARANJA, 2)
            return

        x, y, ancho, alto = resultado.region
        color = VERDE if resultado.fiable else NARANJA
        cv2.rectangle(imagen, (x, y), (x + ancho, y + alto), color, 2)

        etiqueta = f"{resultado.emocion_es} {resultado.intensidad:.0f}% ({resultado.nivel})"
        cv2.putText(imagen, etiqueta, (x, max(y - 10, 25)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

        # Barras con el porcentaje de cada emoción, en la esquina superior izquierda.
        for i, (nombre, valor) in enumerate(resultado.puntuaciones.items()):
            fila = 25 + i * 22
            cv2.putText(imagen, f"{traducir(nombre):<12}", (10, fila),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, BLANCO, 1)
            cv2.rectangle(imagen, (120, fila - 12), (120 + int(valor * 1.5), fila - 2),
                          color, -1)

    print("Cargando el modelo de emociones (la primera vez tarda porque lo descarga)...")
    cargar_modelo()
    print("Listo. Pulsa 'q' o ESC en la ventana para salir.")

    ultimo_resultado = None
    numero_fotograma = 0

    try:
        with Camara() as camara:
            while True:
                # Se voltea como un espejo antes de analizar, para que el
                # recuadro coincida con la imagen que se ve en pantalla.
                fotograma = cv2.flip(camara.leer_fotograma(), 1)

                # Analizar cada imagen haría el vídeo muy lento, así que solo
                # se analiza una de cada N y entretanto se reutiliza el resultado.
                if numero_fotograma % config.ANALIZAR_CADA_N_FOTOGRAMAS == 0:
                    ultimo_resultado = detectar_emocion(fotograma)
                numero_fotograma += 1

                dibujar_resultado(fotograma, ultimo_resultado)
                cv2.imshow("Detector de emociones - Espejo Emocional", fotograma)

                tecla = cv2.waitKey(1) & 0xFF
                if tecla in (ord("q"), 27):  # 27 = tecla ESC
                    break
    except CamaraError as error:
        print(f"Error: {error}")
    finally:
        cv2.destroyAllWindows()
        print("Cámara cerrada.")