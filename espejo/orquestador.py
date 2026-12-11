"""
orquestador.py
--------------
El "director de orquesta" del proyecto: une todos los pasos en orden.
Los demás módulos hacen cada uno una sola cosa; este decide el orden.

El recorrido completo, de la CARA a la IMAGEN:

    cámara (ráfaga de fotos) -> detector de emociones -> generador de prompt
                                                      -> generador de imagen

Funciones principales:
- de_cara_a_prompt():  cámara -> emoción -> prompt
- de_cara_a_imagen():  cámara -> emoción -> prompt -> imagen

Prueba con la cámara en directo (desde la carpeta raíz del proyecto):
    python -m espejo.orquestador
"""

from dataclasses import dataclass

from espejo.camara import capturar_fotos
from espejo.detector_emociones import (
    ResultadoEmocion,
    detectar_emocion_promediada,
)
from espejo.detector_emociones import cargar_modelo as cargar_modelo_emociones
from espejo.generador_imagen import ImagenGenerada, generar_imagen
from espejo.generador_prompt import PromptGenerado, generar_prompt


@dataclass
class ResultadoEspejo:
    """Todo lo que produce una pasada del espejo."""

    emocion: ResultadoEmocion           # qué emoción se ha detectado y con qué intensidad
    prompt: PromptGenerado              # el texto para la IA de imágenes
    imagen: ImagenGenerada = None       # la imagen creada (None si aún no se ha generado)


def preparar():
    """
    Carga el modelo de emociones al arrancar la aplicación, para que la
    espera de la primera vez no ocurra al hacer la primera foto.
    La IA de imágenes (FLUX) no hay que cargarla: está en internet.
    """
    cargar_modelo_emociones()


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
    """Hace una ráfaga de fotos con la cámara y genera el prompt."""
    return de_fotos_a_prompt(capturar_fotos())


def anadir_imagen(resultado):
    """
    Último paso: genera la imagen a partir del prompt de un ResultadoEspejo
    y la guarda en ese mismo resultado.
    """
    resultado.imagen = generar_imagen(resultado.prompt.texto, nombre=resultado.emocion.emocion)
    return resultado


def de_fotos_a_imagen(fotos):
    """
    El recorrido completo a partir de unas fotos: emoción -> prompt -> imagen.
    Devuelve un ResultadoEspejo, o None si no hay ninguna cara en las fotos.
    """
    resultado = de_fotos_a_prompt(fotos)
    if resultado is None:
        return None
    return anadir_imagen(resultado)


def de_cara_a_imagen():
    """
    El recorrido completo desde la cámara: hace la ráfaga de fotos, detecta
    la emoción, genera el prompt y crea la imagen.
    Es lo que usará la aplicación al pulsar el botón "Capturar emoción".
    """
    return de_fotos_a_imagen(capturar_fotos())


# ---------------------------------------------------------------------------
# Prueba del módulo: cámara en directo con el porcentaje de cada emoción.
# Al pulsar ESPACIO se genera el prompt y la imagen con las últimas fotos,
# y la imagen se muestra en una segunda ventana.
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
    from espejo.generador_imagen import ErrorImagen, claves_configuradas
    from espejo.visualizacion import (
        ajustar_a_tamano,
        dibujar_estado,
        dibujar_resultado,
        pil_a_opencv,
    )

    TECLA_ESPACIO = 32
    TECLA_ESC = 27

    print("Cargando el modelo de emociones...")
    preparar()
    if not claves_configuradas():
        print("Aviso: faltan las claves de Cloudflare en el fichero .env; "
              "no se podrán generar imágenes.")
    print("Listo. En la ventana: ESPACIO = generar imagen, Q o ESC = salir.")

    suavizador = SuavizadorEmociones()
    # Mientras la ventana está abierta, la cámara está ocupada, así que no se
    # puede usar capturar_fotos(). En su lugar se guardan aquí las últimas
    # fotos (una cada PAUSA_ENTRE_FOTOS segundos) y se usan al pulsar ESPACIO.
    ultimas_fotos = deque(maxlen=config.FOTOS_PARA_PROMEDIAR)
    estado = {
        "resultado": None,      # emoción en directo (la que se dibuja)
        "analizando": False,    # hay un análisis en directo en marcha
        "generando": False,     # se está generando el prompt o la imagen
        "imagen_nueva": None,   # imagen lista para mostrar en la segunda ventana
        "mensaje": "ESPACIO: generar imagen  |  Q: salir",
    }

    def analizar_en_segundo_plano(imagen):
        """Analiza la emoción en directo sin congelar el vídeo."""
        estado["resultado"] = suavizador.actualizar(detectar_emocion(imagen))
        estado["analizando"] = False

    def generar_en_segundo_plano(fotos):
        """Genera el prompt y la imagen sin congelar el vídeo."""
        estado["mensaje"] = "Generando prompt..."
        resultado = de_fotos_a_prompt(fotos)

        if resultado is None:
            print("\nNo se ha detectado ninguna cara en las fotos.")
            estado["mensaje"] = "Sin cara en las fotos. Prueba otra vez (ESPACIO)"
            estado["generando"] = False
            return

        emocion = resultado.emocion
        print(f"\nEmoción: {emocion.emocion_es} ({emocion.intensidad:.0f} %, {emocion.nivel})")
        print(f"Prompt ({resultado.prompt.origen}): {resultado.prompt.texto}")
        if resultado.prompt.aviso:
            print(f"Aviso: {resultado.prompt.aviso}")

        estado["mensaje"] = "Generando imagen..."
        try:
            anadir_imagen(resultado)
        except ErrorImagen as error:
            print(f"No se ha podido generar la imagen: {error}")
            estado["mensaje"] = "Error al generar la imagen (mira la terminal)"
            estado["generando"] = False
            return
        print(f"Imagen generada en {resultado.imagen.segundos:.1f} s"
              + (f" -> {resultado.imagen.ruta}" if resultado.imagen.ruta else ""))

        # Las ventanas de OpenCV solo se pueden abrir desde el hilo principal,
        # así que aquí solo se deja la imagen preparada y el bucle la muestra.
        estado["imagen_nueva"] = pil_a_opencv(resultado.imagen.imagen)
        estado["mensaje"] = "Imagen lista  |  ESPACIO: otra  |  Q: salir"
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
                # Mientras se genera la imagen se pausa, para dejarle todo el
                # procesador a la IA de imágenes.
                if not estado["analizando"] and not estado["generando"]:
                    estado["analizando"] = True
                    threading.Thread(target=analizar_en_segundo_plano,
                                     args=(fotograma.copy(),), daemon=True).start()

                dibujar_resultado(fotograma, estado["resultado"])
                dibujar_estado(fotograma, estado["mensaje"])
                cv2.imshow("Espejo Emocional - camara", fotograma)

                # Si hay una imagen nueva, se muestra en una segunda ventana.
                if estado["imagen_nueva"] is not None:
                    # Se muestra con el mismo tamaño que la ventana de la cámara.
                    alto, ancho = fotograma.shape[:2]
                    cv2.imshow("Espejo Emocional - imagen generada",
                               ajustar_a_tamano(estado["imagen_nueva"], ancho, alto))
                    estado["imagen_nueva"] = None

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