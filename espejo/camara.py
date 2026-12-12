"""
camara.py - LA WEBCAM
=====================

Qué hace:
    Enciende la webcam, lee imágenes y la apaga. Solo eso.

Cómo funciona:
    Usa OpenCV (librería cv2). Cada imagen que devuelve es una matriz de
    números (NumPy) con los colores en orden BGR (azul, verde, rojo), que es
    el formato propio de OpenCV.

Qué contiene:
    - CamaraError:   error propio con un mensaje claro.
    - Camara:        clase con abrir(), leer_fotograma() y cerrar().
    - bgr_a_rgb():   cambia el orden de los colores para mostrar la imagen en la web.

Quién lo usa:
    interfaz.py (la web) y las pruebas con ventana del detector y el orquestador.

Prueba (desde la carpeta raíz del proyecto):
    python -m espejo.camara
"""

import platform

import cv2

from espejo import config


class CamaraError(Exception):
    """Error propio para cuando la cámara no se puede abrir o leer."""


class Camara:
    """Controla la webcam del ordenador."""

    def __init__(self, indice=config.INDICE_CAMARA):
        self.indice = indice
        self.captura = None  # aquí se guarda la cámara de OpenCV (None = apagada)

    def abrir(self):
        """Enciende la webcam y la deja lista para leer imágenes."""
        # En Windows se usa DirectShow (CAP_DSHOW), que abre la cámara más rápido.
        if platform.system() == "Windows":
            self.captura = cv2.VideoCapture(self.indice, cv2.CAP_DSHOW)
        else:
            self.captura = cv2.VideoCapture(self.indice)

        if not self.captura.isOpened():
            self.captura = None
            raise CamaraError(
                f"No se pudo abrir la cámara {self.indice}. Comprueba que está "
                "conectada y que ninguna otra aplicación (Teams, Zoom...) la está usando."
            )

        self.captura.set(cv2.CAP_PROP_FRAME_WIDTH, config.ANCHO_CAMARA)
        self.captura.set(cv2.CAP_PROP_FRAME_HEIGHT, config.ALTO_CAMARA)

        # Se tiran las primeras imágenes, que salen oscuras mientras ajusta la luz.
        for _ in range(config.FOTOGRAMAS_CALENTAMIENTO):
            self.captura.read()

    def leer_fotograma(self):
        """Devuelve la imagen que está viendo la cámara ahora mismo (en BGR)."""
        if self.captura is None:
            raise CamaraError("La cámara no está abierta.")

        correcto, fotograma = self.captura.read()
        if not correcto:
            raise CamaraError("No se pudo leer la imagen de la cámara.")
        return fotograma

    def cerrar(self):
        """Apaga la webcam para que otras aplicaciones puedan usarla."""
        if self.captura is not None:
            self.captura.release()
            self.captura = None

    # Estos dos métodos permiten usar la cámara con "with":
    #     with Camara() as camara:
    #         foto = camara.leer_fotograma()
    # Al salir del "with", la cámara se apaga sola, aunque haya un error.
    def __enter__(self):
        self.abrir()
        return self

    def __exit__(self, tipo_error, error, traza):
        self.cerrar()


def bgr_a_rgb(fotograma):
    """
    Cambia el orden de los colores de BGR (OpenCV) a RGB (el normal).
    Sin esto, en la web los tonos rojos se verían azules y al revés.
    """
    return cv2.cvtColor(fotograma, cv2.COLOR_BGR2RGB)


# ===========================================================================
# PRUEBA: muestra la webcam en una ventana. Pulsa Q o ESC para salir.
# (Solo se ejecuta al lanzar este fichero directamente, no al importarlo.)
# ===========================================================================
if __name__ == "__main__":
    TECLA_ESC = 27

    print("Abriendo la cámara... Pulsa Q o ESC en la ventana para salir.")
    try:
        with Camara() as camara:
            while True:
                fotograma = camara.leer_fotograma()
                espejo = cv2.flip(fotograma, 1)  # volteo horizontal: efecto espejo
                cv2.imshow("Prueba de camara", espejo)

                # waitKey(1) espera 1 ms a que se pulse una tecla. "& 0xFF" se
                # queda solo con el código de la tecla (en algunos sistemas
                # waitKey devuelve números más largos).
                tecla = cv2.waitKey(1) & 0xFF
                if tecla in (ord("q"), TECLA_ESC):
                    break
    except CamaraError as error:
        print(f"Error: {error}")
    finally:
        cv2.destroyAllWindows()
        print("Cámara cerrada.")