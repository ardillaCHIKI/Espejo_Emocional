"""
visualizacion.py - DIBUJAR ENCIMA DE LA IMAGEN DE LA CÁMARA
===========================================================

Qué hace:
    Dibuja sobre la imagen de la cámara (con OpenCV):
        - el recuadro de la cara y la emoción detectada,
        - una barra con el porcentaje de cada una de las 7 emociones,
        - una franja de estado abajo (solo en la prueba del orquestador).
    No tiene IA: solo dibuja lo que le dan.

Qué contiene:
    - dibujar_resultado():  recuadro, emoción y barras. (Lo usa también la web.)
    - dibujar_estado():     mensaje en la parte de abajo.
    - pil_a_opencv():       convierte la imagen de la IA al formato de OpenCV.
    - ajustar_a_tamano():   encaja una imagen en un tamaño sin deformarla.

Quién lo usa:
    interfaz.py y las pruebas del detector y del orquestador.
"""

import cv2
import numpy as np

from espejo.emociones import traducir

# Colores en formato BGR (azul, verde, rojo), que es el que usa OpenCV.
VERDE = (80, 200, 120)        # emoción clara (fiable)
NARANJA = (91, 138, 255)      # emoción poco clara o sin cara
BLANCO = (238, 243, 246)
FONDO_OSCURO = (43, 22, 20)   # el mismo azul oscuro que la web

FUENTE = cv2.FONT_HERSHEY_SIMPLEX


def dibujar_resultado(imagen, resultado):
    """Dibuja el recuadro de la cara, la emoción y una barra por emoción."""
    if resultado is None:
        cv2.putText(imagen, "Sin cara detectada", (20, 40), FUENTE, 0.9, NARANJA, 2)
        return

    # Recuadro de la cara: verde si la emoción es clara, naranja si no.
    x, y, ancho, alto = resultado.region
    color = VERDE if resultado.fiable else NARANJA
    cv2.rectangle(imagen, (x, y), (x + ancho, y + alto), color, 2)

    # Texto encima del recuadro. Ej.: "feliz 87% (muy)".
    etiqueta = f"{resultado.emocion_es} {resultado.intensidad:.0f}% ({resultado.nivel})"
    cv2.putText(imagen, etiqueta, (x, max(y - 10, 25)), FUENTE, 0.8, color, 2)

    # Una barra por emoción en la esquina de arriba a la izquierda.
    for numero, (nombre, porcentaje) in enumerate(resultado.puntuaciones.items()):
        fila = 25 + numero * 22  # cada barra, 22 píxeles más abajo que la anterior
        cv2.putText(imagen, traducir(nombre), (10, fila), FUENTE, 0.5, BLANCO, 1)
        largo_barra = int(porcentaje * 1.5)  # 100 % = 150 píxeles
        cv2.rectangle(imagen, (120, fila - 12), (120 + largo_barra, fila - 2), color, -1)


def dibujar_estado(imagen, texto):
    """Escribe un mensaje sobre una franja oscura en la parte de abajo."""
    alto, ancho = imagen.shape[:2]
    cv2.rectangle(imagen, (0, alto - 36), (ancho, alto), FONDO_OSCURO, -1)
    cv2.putText(imagen, texto, (10, alto - 12), FUENTE, 0.6, BLANCO, 1)


def pil_a_opencv(imagen_pil):
    """
    Convierte la imagen de la IA (Pillow, colores RGB) al formato de OpenCV
    (matriz de NumPy, colores BGR) para poder enseñarla en una ventana.
    """
    return cv2.cvtColor(np.array(imagen_pil), cv2.COLOR_RGB2BGR)


def ajustar_a_tamano(imagen, ancho, alto):
    """
    Encaja una imagen en un rectángulo de ancho x alto SIN deformarla:
    la escala hasta que quepa y rellena lo que sobra con bandas oscuras.
    Ej.: la imagen de 1024x1024 se enseña al tamaño de la cámara (640x480).
    """
    alto_original, ancho_original = imagen.shape[:2]
    escala = min(ancho / ancho_original, alto / alto_original)
    nuevo_ancho = int(ancho_original * escala)
    nuevo_alto = int(alto_original * escala)
    reducida = cv2.resize(imagen, (nuevo_ancho, nuevo_alto), interpolation=cv2.INTER_AREA)

    # Fondo oscuro del tamaño final, con la imagen pegada en el centro.
    lienzo = np.full((alto, ancho, 3), FONDO_OSCURO, dtype=np.uint8)
    x = (ancho - nuevo_ancho) // 2
    y = (alto - nuevo_alto) // 2
    lienzo[y:y + nuevo_alto, x:x + nuevo_ancho] = reducida
    return lienzo