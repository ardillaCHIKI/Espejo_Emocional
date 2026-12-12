"""
detector_emociones.py - IA 1: RECONOCER LA EMOCIÓN DE LA CARA
=============================================================

Qué hace:
    Recibe una foto de la cámara y dice qué emoción muestra la cara,
    con qué intensidad y dónde está la cara en la foto.

Cómo funciona:
    Usa DeepFace, una librería con modelos de IA ya entrenados. Trabaja en
    dos pasos:
        1. Un DETECTOR busca la cara en la foto (config.DETECTOR_CARAS).
        2. Un CLASIFICADOR mira la cara y da un porcentaje a cada una de las
           7 emociones (feliz, triste, enfadado, sorprendido, asustado,
           asqueado y neutral). Gana la de mayor porcentaje.

    Para que el resultado sea más fiable, no se usa una sola foto: se hace
    la MEDIA de varias. Así un parpadeo o un reflejo no cambian el resultado.

Qué contiene:
    - ResultadoEmocion:              todos los datos de la emoción detectada.
    - cargar_modelo():               carga DeepFace al arrancar.
    - detectar_emocion():            analiza UNA foto.
    - promediar():                   hace la media de varios resultados.
    - detectar_emocion_promediada(): analiza VARIAS fotos y hace la media.
    - SuavizadorEmociones:           media de los últimos resultados (para el vídeo).

Quién lo usa:
    orquestador.py y interfaz.py

Prueba con la webcam (desde la carpeta raíz del proyecto):
    python -m espejo.detector_emociones
"""

import os
import threading
from collections import deque
from dataclasses import dataclass

# Oculta los mensajes técnicos de TensorFlow (la librería que usa DeepFace).
# Tiene que ir ANTES de importar DeepFace para que tenga efecto.
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np
from deepface import DeepFace

from espejo import config
from espejo.emociones import nivel_intensidad, traducir

# DeepFace no puede analizar dos imágenes a la vez desde hilos distintos.
# Este candado hace que, si dos partes del programa lo piden a la vez
# (el vídeo en directo y el botón), una espere a que termine la otra.
bloqueo_deepface = threading.Lock()


@dataclass
class ResultadoEmocion:
    """Todos los datos de la emoción detectada en una cara."""

    emocion: str        # en inglés, como la da DeepFace. Ej.: "happy"
    emocion_es: str     # en español. Ej.: "feliz"
    intensidad: float   # porcentaje de esa emoción (0-100)
    nivel: str          # "un poco", "bastante" o "muy"
    fiable: bool        # True si la intensidad llega al mínimo de config.py
    puntuaciones: dict  # porcentaje de cada una de las 7 emociones
    region: tuple       # dónde está la cara: (x, y, ancho, alto)


def cargar_modelo():
    """
    Carga DeepFace en memoria analizando una imagen negra de prueba.

    La primera vez que se usa, DeepFace descarga y carga su modelo, y tarda.
    Haciéndolo al arrancar, esa espera no ocurre en la primera foto real.
    """
    imagen_negra = np.zeros((100, 100, 3), dtype=np.uint8)
    DeepFace.analyze(
        img_path=imagen_negra,
        actions=["emotion"],
        detector_backend=config.DETECTOR_CARAS,
        enforce_detection=False,  # en una imagen negra no hay cara: que no dé error
        silent=True,
    )


def crear_resultado(puntuaciones, region):
    """
    Construye un ResultadoEmocion a partir de los porcentajes de las 7 emociones.
    La emoción elegida es la que tiene el porcentaje más alto.
    """
    emocion = max(puntuaciones, key=puntuaciones.get)  # la de mayor porcentaje
    intensidad = puntuaciones[emocion]

    return ResultadoEmocion(
        emocion=emocion,
        emocion_es=traducir(emocion),
        intensidad=intensidad,
        nivel=nivel_intensidad(intensidad),
        fiable=intensidad >= config.UMBRAL_EMOCION_FIABLE,
        puntuaciones=puntuaciones,
        region=region,
    )


def area_de_la_cara(cara):
    """Ancho x alto de una cara detectada por DeepFace (para elegir la más grande)."""
    return cara["region"]["w"] * cara["region"]["h"]


def detectar_emocion(fotograma):
    """
    Analiza UNA foto (en formato BGR de OpenCV).
    Devuelve un ResultadoEmocion, o None si no hay ninguna cara.
    """
    try:
        with bloqueo_deepface:
            caras = DeepFace.analyze(
                img_path=fotograma,
                actions=["emotion"],              # solo nos interesan las emociones
                detector_backend=config.DETECTOR_CARAS,
                enforce_detection=True,           # si no hay cara, da un error
                align=True,                       # endereza la cara antes de analizarla
                silent=True,                      # sin mensajes en la terminal
            )
    except ValueError:
        # Es el error que da DeepFace cuando no encuentra ninguna cara.
        return None

    # Se quitan las detecciones dudosas (cosas que no son caras de verdad).
    caras_seguras = []
    for cara in caras:
        if cara.get("face_confidence", 0) >= config.UMBRAL_CONFIANZA_CARA:
            caras_seguras.append(cara)
    if not caras_seguras:
        return None

    # Si hay varias personas, se elige la cara más grande (la más cercana).
    cara = max(caras_seguras, key=area_de_la_cara)

    # Los porcentajes vienen en un formato de NumPy: se pasan a números normales.
    puntuaciones = {}
    for nombre, valor in cara["emotion"].items():
        puntuaciones[nombre] = float(valor)

    zona = cara["region"]
    region = (zona["x"], zona["y"], zona["w"], zona["h"])
    return crear_resultado(puntuaciones, region)


def promediar(resultados):
    """
    Junta varios resultados en uno haciendo la MEDIA de cada emoción.
    Ignora los None (fotos sin cara). Si no queda ninguno, devuelve None.
    """
    validos = [resultado for resultado in resultados if resultado is not None]
    if not validos:
        return None

    medias = {}
    for nombre in validos[0].puntuaciones:
        suma = sum(resultado.puntuaciones[nombre] for resultado in validos)
        medias[nombre] = suma / len(validos)

    # La posición de la cara se toma del resultado más reciente.
    return crear_resultado(medias, validos[-1].region)


def detectar_emocion_promediada(fotos):
    """
    Analiza varias fotos de la misma persona y devuelve la media.
    Es lo que se usa al pulsar "Capturar emoción".
    """
    resultados = [detectar_emocion(foto) for foto in fotos]
    return promediar(resultados)


class SuavizadorEmociones:
    """
    Para el vídeo en directo: guarda los últimos resultados y devuelve su
    media, para que la emoción que se ve no salte de una imagen a otra.
    """

    def __init__(self, cuantos=config.FOTOS_PARA_PROMEDIAR, fallos_permitidos=3):
        self.ultimos = deque(maxlen=cuantos)  # una "cola" que solo guarda los últimos N
        self.fallos_seguidos = 0
        self.fallos_permitidos = fallos_permitidos

    def actualizar(self, resultado):
        """Añade un resultado nuevo y devuelve la media de los últimos."""
        if resultado is None:
            # Un fallo suelto (un parpadeo) se ignora. Si se repite, es que
            # ya no hay nadie delante de la cámara: se borra todo.
            self.fallos_seguidos += 1
            if self.fallos_seguidos >= self.fallos_permitidos:
                self.ultimos.clear()
                return None
        else:
            self.fallos_seguidos = 0
            self.ultimos.append(resultado)

        return promediar(list(self.ultimos))


# ===========================================================================
# PRUEBA: webcam con la cara recuadrada y sus emociones. Q o ESC para salir.
# (Solo se ejecuta al lanzar este fichero directamente, no al importarlo.)
# ===========================================================================
if __name__ == "__main__":
    import cv2

    from espejo.camara import Camara, CamaraError
    from espejo.visualizacion import dibujar_resultado

    TECLA_ESC = 27

    print("Cargando DeepFace (la primera vez tarda porque descarga el modelo)...")
    cargar_modelo()
    print("Listo. Pulsa Q o ESC en la ventana para salir.")

    suavizador = SuavizadorEmociones()
    estado = {"resultado": None, "analizando": False}

    def analizar_en_segundo_plano(imagen):
        """Analiza en otro hilo, para que el vídeo no se congele mientras tanto."""
        estado["resultado"] = suavizador.actualizar(detectar_emocion(imagen))
        estado["analizando"] = False

    try:
        with Camara() as camara:
            while True:
                fotograma = cv2.flip(camara.leer_fotograma(), 1)  # efecto espejo

                # Si no hay ningún análisis en marcha, se empieza otro con esta imagen.
                if not estado["analizando"]:
                    estado["analizando"] = True
                    hilo = threading.Thread(target=analizar_en_segundo_plano,
                                            args=(fotograma.copy(),), daemon=True)
                    hilo.start()

                dibujar_resultado(fotograma, estado["resultado"])
                cv2.imshow("Detector de emociones", fotograma)

                tecla = cv2.waitKey(1) & 0xFF
                if tecla in (ord("q"), TECLA_ESC):
                    break
    except CamaraError as error:
        print(f"Error: {error}")
    finally:
        cv2.destroyAllWindows()
        print("Cámara cerrada.")