"""
camara.py
---------
Módulo encargado ÚNICAMENTE de la webcam: abrirla, leer imágenes y cerrarla.

Usa OpenCV (librería cv2). Las imágenes que devuelve OpenCV son matrices de
NumPy en formato BGR (azul, verde, rojo), que es el mismo formato que usará
después DeepFace para detectar la emoción.

Prueba rápida (desde la carpeta raíz del proyecto):
    python -m espejo.camara
"""

import platform
import time

import cv2

from espejo import config


class CamaraError(Exception):
    """Error propio para cuando la cámara no se puede abrir o leer."""


class Camara:
    """Controla la webcam del ordenador."""

    def __init__(self, indice=config.INDICE_CAMARA):
        self.indice = indice
        self._captura = None  # objeto cv2.VideoCapture (None = cámara cerrada)

    def abrir(self):
        """Enciende la webcam y la deja lista para hacer fotos."""
        if self.esta_abierta():
            return

        # En Windows, DirectShow (CAP_DSHOW) abre la cámara más rápido
        # y evita avisos de OpenCV. En Mac y Linux se usa la opción por defecto.
        if platform.system() == "Windows":
            self._captura = cv2.VideoCapture(self.indice, cv2.CAP_DSHOW)
        else:
            self._captura = cv2.VideoCapture(self.indice)

        if not self._captura.isOpened():
            self._captura = None
            raise CamaraError(
                f"No se pudo abrir la cámara {self.indice}. Comprueba que está "
                "conectada, que ninguna otra aplicación (Teams, Zoom, Discord...) "
                "la está usando y que el sistema permite el acceso a la cámara."
            )

        self._captura.set(cv2.CAP_PROP_FRAME_WIDTH, config.ANCHO_CAMARA)
        self._captura.set(cv2.CAP_PROP_FRAME_HEIGHT, config.ALTO_CAMARA)

        # Se descartan las primeras imágenes mientras la cámara ajusta la luz.
        for _ in range(config.FOTOGRAMAS_CALENTAMIENTO):
            self._captura.read()

    def esta_abierta(self):
        """Devuelve True si la cámara está encendida."""
        return self._captura is not None and self._captura.isOpened()

    def leer_fotograma(self):
        """Devuelve la imagen que está viendo la cámara en este momento (BGR)."""
        if not self.esta_abierta():
            raise CamaraError("La cámara no está abierta. Llama antes a abrir().")

        correcto, fotograma = self._captura.read()
        if not correcto or fotograma is None:
            raise CamaraError("No se pudo leer la imagen de la cámara.")
        return fotograma

    def cerrar(self):
        """Apaga la webcam y libera el recurso para otras aplicaciones."""
        if self._captura is not None:
            self._captura.release()
            self._captura = None

    # Estos dos métodos permiten usar la clase con "with":
    #     with Camara() as camara:
    #         foto = camara.leer_fotograma()
    # Así la cámara se cierra sola al terminar, aunque haya un error.
    def __enter__(self):
        self.abrir()
        return self

    def __exit__(self, tipo, valor, traza):
        self.cerrar()


def capturar_foto(indice=config.INDICE_CAMARA):
    """
    Atajo para la aplicación: enciende la cámara, hace UNA foto y la apaga.

    La cámara solo está encendida el tiempo justo para hacer la foto,
    y la foto no se guarda en el disco (privacidad).
    """
    with Camara(indice) as camara:
        return camara.leer_fotograma()


def capturar_fotos(cantidad=config.FOTOS_PARA_PROMEDIAR,
                   pausa=config.PAUSA_ENTRE_FOTOS,
                   indice=config.INDICE_CAMARA):
    """
    Hace una ráfaga de varias fotos seguidas, encendiendo la cámara una sola vez.

    Sirve para que el detector haga la media de varias fotos en lugar de
    fiarse de una sola (que puede salir con un parpadeo o un reflejo).
    Las fotos no se guardan en el disco (privacidad).
    """
    fotos = []
    with Camara(indice) as camara:
        for _ in range(cantidad):
            fotos.append(camara.leer_fotograma())
            time.sleep(pausa)
    return fotos


def bgr_a_rgb(fotograma):
    """
    Convierte una imagen de BGR (formato de OpenCV) a RGB.
    Hace falta para mostrar la foto con los colores correctos en la interfaz.
    """
    return cv2.cvtColor(fotograma, cv2.COLOR_BGR2RGB)


# ---------------------------------------------------------------------------
# Prueba del módulo: muestra la webcam en directo en una ventana.
# Solo se ejecuta al lanzar este fichero directamente, no al importarlo.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Abriendo la cámara... Pulsa 'q' o ESC en la ventana para salir.")

    try:
        with Camara() as camara:
            while True:
                fotograma = camara.leer_fotograma()

                # Se voltea en horizontal solo para verlo como un espejo.
                cv2.imshow("Prueba de camara - Espejo Emocional", cv2.flip(fotograma, 1))

                tecla = cv2.waitKey(1) & 0xFF
                if tecla in (ord("q"), 27):  # 27 = tecla ESC
                    break
    except CamaraError as error:
        print(f"Error: {error}")
    finally:
        cv2.destroyAllWindows()
        print("Cámara cerrada.")