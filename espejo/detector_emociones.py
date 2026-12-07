"""
detector_emociones.py
---------------------
Módulo encargado de reconocer la emoción de una cara usando DeepFace.

Recibe una imagen (la foto de la cámara) y devuelve:
- la emoción dominante (por ejemplo, "feliz"),
- su intensidad (por ejemplo, 95 %),
- dónde está la cara en la imagen.

DeepFace es una librería con modelos de IA ya entrenados para analizar caras.
Trabaja en dos pasos:
  1. Un DETECTOR localiza la cara en la imagen (el que se elige en
     config.DETECTOR_CARAS).
  2. Un CLASIFICADOR mira esa cara y da un porcentaje a cada una de las
     7 emociones. La emoción elegida es la de mayor porcentaje, también
     cuando es "neutral": todas las emociones generan prompt.

Para que el resultado sea más fiable, no nos fiamos de una sola imagen:
se analizan varias y se hace la MEDIA de los porcentajes. Así un fallo
puntual (un parpadeo, un reflejo en las gafas) no cambia el resultado.

Prueba en vivo con la webcam (desde la carpeta raíz del proyecto):
    python -m espejo.detector_emociones
"""

import os
from collections import deque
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
    Carga en memoria el detector de caras y el modelo de emociones.

    La primera vez, DeepFace los descarga de internet, lo que tarda un rato.
    Llamando a esta función al arrancar, esa espera ocurre al principio
    y no al hacer la primera foto.
    """
    imagen_vacia = np.zeros((100, 100, 3), dtype=np.uint8)
    DeepFace.analyze(
        img_path=imagen_vacia,
        actions=["emotion"],
        detector_backend=config.DETECTOR_CARAS,
        enforce_detection=False,
        silent=True,
    )


def _crear_resultado(puntuaciones, region):
    """Construye un ResultadoEmocion a partir de los porcentajes de cada emoción."""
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


def detectar_emocion(fotograma):
    """
    Analiza UNA imagen (formato BGR de OpenCV) y devuelve un ResultadoEmocion.
    Si no hay ninguna cara en la imagen, devuelve None.
    """
    try:
        caras = DeepFace.analyze(
            img_path=fotograma,
            actions=["emotion"],
            detector_backend=config.DETECTOR_CARAS,
            enforce_detection=True,  # si no hay cara, DeepFace lanza un error
            align=True,              # endereza la cara usando la posición de los ojos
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

    puntuaciones = {nombre: float(valor) for nombre, valor in cara["emotion"].items()}
    r = cara["region"]
    return _crear_resultado(puntuaciones, (r["x"], r["y"], r["w"], r["h"]))


def promediar(resultados):
    """
    Combina varios resultados en uno solo haciendo la media de cada emoción.
    Ignora los None (imágenes sin cara). Si no queda ninguno, devuelve None.
    """
    validos = [r for r in resultados if r is not None]
    if not validos:
        return None

    puntuaciones = {
        nombre: sum(r.puntuaciones[nombre] for r in validos) / len(validos)
        for nombre in validos[0].puntuaciones
    }
    # Para la posición de la cara usamos la del resultado más reciente.
    return _crear_resultado(puntuaciones, validos[-1].region)


def detectar_emocion_promediada(fotogramas):
    """
    Analiza varias fotos seguidas de la misma persona y devuelve la media.
    Es lo que usará la aplicación al pulsar "Capturar emoción".
    """
    return promediar([detectar_emocion(foto) for foto in fotogramas])


class SuavizadorEmociones:
    """
    Para vídeo en directo: guarda los últimos resultados y devuelve su media,
    para que la emoción mostrada no cambie bruscamente de una imagen a otra.
    """

    def __init__(self, tamano=config.FOTOS_PARA_PROMEDIAR, max_fallos=3):
        self._historial = deque(maxlen=tamano)  # solo guarda los últimos N
        self._fallos = 0
        self._max_fallos = max_fallos

    def actualizar(self, resultado):
        """Añade un resultado nuevo y devuelve la media de los últimos."""
        if resultado is None:
            # Un fallo suelto se ignora; si se repite, es que ya no hay cara.
            self._fallos += 1
            if self._fallos >= self._max_fallos:
                self._historial.clear()
                return None
        else:
            self._fallos = 0
            self._historial.append(resultado)

        return promediar(list(self._historial))


# ---------------------------------------------------------------------------
# Prueba del módulo: webcam en directo con la cara recuadrada y su emoción.
# Solo se ejecuta al lanzar este fichero directamente, no al importarlo.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import threading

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

    print("Cargando los modelos (la primera vez tarda porque los descarga)...")
    cargar_modelo()
    print("Listo. Pulsa 'q' o ESC en la ventana para salir.")

    suavizador = SuavizadorEmociones()
    estado = {"resultado": None, "analizando": False}

    def analizar_en_segundo_plano(imagen):
        """Analiza una imagen en un hilo aparte para que el vídeo no se congele."""
        estado["resultado"] = suavizador.actualizar(detectar_emocion(imagen))
        estado["analizando"] = False

    try:
        with Camara() as camara:
            while True:
                # Se voltea como un espejo antes de analizar, para que el
                # recuadro coincida con la imagen que se ve en pantalla.
                fotograma = cv2.flip(camara.leer_fotograma(), 1)

                # El análisis tarda más que leer una imagen de la cámara, así que
                # se hace en un hilo aparte: el vídeo sigue fluido y, cuando
                # termina un análisis, empieza el siguiente con la imagen actual.
                if not estado["analizando"]:
                    estado["analizando"] = True
                    threading.Thread(target=analizar_en_segundo_plano,
                                     args=(fotograma.copy(),), daemon=True).start()

                dibujar_resultado(fotograma, estado["resultado"])
                cv2.imshow("Detector de emociones - Espejo Emocional", fotograma)

                tecla = cv2.waitKey(1) & 0xFF
                if tecla in (ord("q"), 27):  # 27 = tecla ESC
                    break
    except CamaraError as error:
        print(f"Error: {error}")
    finally:
        cv2.destroyAllWindows()
        print("Cámara cerrada.")