"""
visualizacion.py
----------------
Funciones para DIBUJAR sobre la imagen de la cámara:
- el recuadro de la cara y la emoción detectada,
- una barra con el porcentaje de cada emoción,
- una línea de estado en la parte de abajo.

Solo se usan en las pruebas con ventana de OpenCV (detector y orquestador).
No contiene IA: únicamente dibuja lo que le dan.
"""

import cv2
import numpy as np

from espejo.emociones import traducir

# Colores en formato BGR (azul, verde, rojo), que es el que usa OpenCV.
VERDE = (80, 200, 120)
NARANJA = (91, 138, 255)
BLANCO = (238, 243, 246)
FONDO_ESTADO = (43, 22, 20)

FUENTE = cv2.FONT_HERSHEY_SIMPLEX


def dibujar_resultado(imagen, resultado):
    """Dibuja el recuadro de la cara, la emoción y una barra por emoción."""
    if resultado is None:
        cv2.putText(imagen, "Sin cara detectada", (20, 40), FUENTE, 0.9, NARANJA, 2)
        return

    x, y, ancho, alto = resultado.region
    color = VERDE if resultado.fiable else NARANJA
    cv2.rectangle(imagen, (x, y), (x + ancho, y + alto), color, 2)

    etiqueta = f"{resultado.emocion_es} {resultado.intensidad:.0f}% ({resultado.nivel})"
    cv2.putText(imagen, etiqueta, (x, max(y - 10, 25)), FUENTE, 0.8, color, 2)

    # Barras con el porcentaje de cada emoción, en la esquina superior izquierda.
    for i, (nombre, valor) in enumerate(resultado.puntuaciones.items()):
        fila = 25 + i * 22
        cv2.putText(imagen, f"{traducir(nombre):<12}", (10, fila), FUENTE, 0.5, BLANCO, 1)
        cv2.rectangle(imagen, (120, fila - 12), (120 + int(valor * 1.5), fila - 2), color, -1)


def pil_a_opencv(imagen_pil):
    """
    Convierte una imagen de Pillow (la que devuelve la IA de imágenes, en RGB)
    al formato de OpenCV (matriz de NumPy en BGR) para mostrarla en una ventana.
    """
    return cv2.cvtColor(np.array(imagen_pil), cv2.COLOR_RGB2BGR)


def ajustar_a_tamano(imagen, ancho, alto):
    """
    Encaja una imagen en un rectángulo de ancho x alto SIN deformarla:
    la reduce (o amplía) hasta que quepa y rellena lo que sobra con bandas
    oscuras a los lados, como una película en una tele.
    """
    alto_original, ancho_original = imagen.shape[:2]
    escala = min(ancho / ancho_original, alto / alto_original)
    nuevo_ancho = int(ancho_original * escala)
    nuevo_alto = int(alto_original * escala)
    redimensionada = cv2.resize(imagen, (nuevo_ancho, nuevo_alto), interpolation=cv2.INTER_AREA)

    lienzo = np.full((alto, ancho, 3), FONDO_ESTADO, dtype=np.uint8)
    x = (ancho - nuevo_ancho) // 2
    y = (alto - nuevo_alto) // 2
    lienzo[y:y + nuevo_alto, x:x + nuevo_ancho] = redimensionada
    return lienzo


def dibujar_estado(imagen, texto):
    """Escribe un mensaje sobre una franja oscura en la parte de abajo."""
    alto, ancho = imagen.shape[:2]
    cv2.rectangle(imagen, (0, alto - 36), (ancho, alto), FONDO_ESTADO, -1)
    cv2.putText(imagen, texto, (10, alto - 12), FUENTE, 0.6, BLANCO, 1)