"""
orquestador.py
--------------
El "director de orquesta" del proyecto: une todos los pasos en orden.
Los demás módulos hacen cada uno una sola cosa; este decide el orden.

De momento hace el camino de la CARA al PROMPT:

    cámara (ráfaga de fotos) -> detector de emociones -> generador de prompt

Más adelante se añadirá el último paso: prompt -> imagen.

Prueba con la cámara en directo (desde la carpeta raíz del proyecto):
    python -m espejo.orquestador
"""

from dataclasses import dataclass

from espejo.camara import capturar_fotos
from espejo.detector_emociones import (
    ResultadoEmocion,
    cargar_modelo,
    detectar_emocion_promediada,
)
from espejo.generador_prompt import PromptGenerado, generar_prompt


@dataclass
class ResultadoEspejo:
    """Todo lo que produce una pasada del espejo."""

    emocion: ResultadoEmocion   # qué emoción se ha detectado y con qué intensidad
    prompt: PromptGenerado      # el texto para la IA de imágenes


def preparar():
    """
    Carga los modelos al arrancar la aplicación, para que la espera de la
    primera vez no ocurra al hacer la primera foto.
    """
    cargar_modelo()


def de_fotos_a_prompt(fotos):
    """
    A partir de varias fotos de la misma persona, detecta la emoción
    (media de todas las fotos) y genera el prompt.

    Devuelve un ResultadoEspejo, o None si no hay ninguna cara en las fotos.
    """
    emocion = detectar_emocion_promediada(fotos)
    if emocion is None:
        return None

    prompt = generar_prompt(emocion.emocion, emocion.nivel)
    return ResultadoEspejo(emocion=emocion, prompt=prompt)


def de_cara_a_prompt():
    """
    Hace una ráfaga de fotos con la cámara y genera el prompt.
    Es lo que usará la aplicación al pulsar el botón "Capturar emoción".
    """
    return de_fotos_a_prompt(capturar_fotos())


# ---------------------------------------------------------------------------
# Prueba del módulo: cámara en directo con el porcentaje de cada emoción.
# Al pulsar ESPACIO se genera el prompt con las últimas fotos de la cámara.
# Solo se ejecuta al lanzar este fichero directamente, no al importarlo.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import threading
    import time
    from collections import deque

    import cv2

    from espejo import config
    from espejo.camara import Camara, CamaraError
    from espejo.detector_emociones import SuavizadorEmociones, detectar_emocion
    from espejo.visualizacion import dibujar_estado, dibujar_resultado

    TECLA_ESPACIO = 32
    TECLA_ESC = 27

    print("Cargando los modelos...")
    preparar()
    print("Listo. En la ventana: ESPACIO = generar prompt, Q o ESC = salir.")

    suavizador = SuavizadorEmociones()
    # Mientras la ventana está abierta, la cámara está ocupada, así que no se
    # puede usar capturar_fotos(). En su lugar se guardan aquí las últimas
    # fotos (una cada PAUSA_ENTRE_FOTOS segundos) y se usan al pulsar ESPACIO.
    ultimas_fotos = deque(maxlen=config.FOTOS_PARA_PROMEDIAR)
    estado = {
        "resultado": None,     # emoción en directo (la que se dibuja)
        "analizando": False,   # hay un análisis en directo en marcha
        "generando": False,    # se está generando un prompt
        "mensaje": "ESPACIO: generar prompt  |  Q: salir",
    }

    def analizar_en_segundo_plano(imagen):
        """Analiza la emoción en directo sin congelar el vídeo."""
        estado["resultado"] = suavizador.actualizar(detectar_emocion(imagen))
        estado["analizando"] = False

    def generar_en_segundo_plano(fotos):
        """Genera el prompt sin congelar el vídeo y lo muestra en la terminal."""
        resultado = de_fotos_a_prompt(fotos)

        if resultado is None:
            print("\nNo se ha detectado ninguna cara en las fotos.")
            estado["mensaje"] = "Sin cara en las fotos. Prueba otra vez (ESPACIO)"
        else:
            emocion = resultado.emocion
            print(f"\nEmoción: {emocion.emocion_es} ({emocion.intensidad:.0f} %, {emocion.nivel})")
            print(f"Prompt ({resultado.prompt.origen}): {resultado.prompt.texto}")
            if resultado.prompt.aviso:
                print(f"Aviso: {resultado.prompt.aviso}")
            estado["mensaje"] = "Prompt listo: mira la terminal  |  ESPACIO: otro"

        estado["generando"] = False

    try:
        with Camara() as camara:
            ultimo_guardado = 0.0
            while True:
                # Se voltea como un espejo para que la imagen se vea natural.
                fotograma = cv2.flip(camara.leer_fotograma(), 1)

                # Se guarda una copia limpia (sin dibujos) cada cierto tiempo.
                ahora = time.monotonic()
                if ahora - ultimo_guardado >= config.PAUSA_ENTRE_FOTOS:
                    ultimas_fotos.append(fotograma.copy())
                    ultimo_guardado = ahora

                # Análisis en directo en un hilo aparte (el vídeo sigue fluido).
                if not estado["analizando"]:
                    estado["analizando"] = True
                    threading.Thread(target=analizar_en_segundo_plano,
                                     args=(fotograma.copy(),), daemon=True).start()

                dibujar_resultado(fotograma, estado["resultado"])
                dibujar_estado(fotograma, "Generando prompt..." if estado["generando"]
                               else estado["mensaje"])
                cv2.imshow("Espejo Emocional - de la cara al prompt", fotograma)

                tecla = cv2.waitKey(1) & 0xFF
                if tecla in (ord("q"), TECLA_ESC):
                    break
                if tecla == TECLA_ESPACIO and not estado["generando"] and ultimas_fotos:
                    estado["generando"] = True
                    threading.Thread(target=generar_en_segundo_plano,
                                     args=(list(ultimas_fotos),), daemon=True).start()
    except CamaraError as error:
        print(f"Error de cámara: {error}")
    finally:
        cv2.destroyAllWindows()
        print("Cámara cerrada.")