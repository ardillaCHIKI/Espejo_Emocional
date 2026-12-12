"""
visualizacion.py - DIBUJAR ENCIMA DE LA IMAGEN DE LA CÁMARA
===========================================================

Qué hace:
    Dibuja sobre la imagen de la cámara (con OpenCV):
        - el recuadro de la cara y la emoción detectada,
        - una barra con el porcentaje de cada una de las 7 emociones.
    No tiene IA: solo dibuja lo que le dan.

Qué contiene:
    - dibujar_resultado():  recuadro, emoción y barras.

Quién lo usa:
    interfaz.py (el vídeo de la web) y la prueba del detector.
"""

import cv2

from espejo.emociones import traducir

# Colores en formato BGR (azul, verde, rojo), que es el que usa OpenCV.
VERDE = (80, 200, 120)     # emoción clara (fiable)
NARANJA = (91, 138, 255)   # emoción poco clara o sin cara
BLANCO = (238, 243, 246)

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