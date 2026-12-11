"""
interfaz.py
-----------
La aplicación web del proyecto, hecha con Streamlit.

Pantalla dividida en dos columnas:
  - IZQUIERDA: la cámara en directo (con el recuadro de la cara y el
    porcentaje de cada emoción) y el botón "Capturar emoción".
  - DERECHA: el espacio donde aparece la imagen generada, junto con la
    emoción detectada y el prompt.

Al pulsar el botón se usan las últimas fotos de la cámara para:
  emoción -> prompt -> imagen
Ese trabajo se hace en segundo plano (en otro hilo), así que la cámara
sigue en directo mientras se genera la imagen.

Este fichero solo se ocupa de MOSTRAR las cosas: el trabajo lo hacen los
demás módulos (cámara, detector, orquestador...).

No se arranca directamente: se lanza desde la raíz del proyecto con
    python main.py
"""

import threading
import time
from collections import deque

import cv2
import streamlit as st

from espejo import config
from espejo.camara import Camara, CamaraError, bgr_a_rgb
from espejo.detector_emociones import SuavizadorEmociones, detectar_emocion
from espejo.generador_imagen import claves_configuradas
from espejo.orquestador import anadir_imagen, de_fotos_a_prompt, preparar
from espejo.visualizacion import dibujar_resultado

# Pausa entre imagen e imagen del vídeo (unas 30 imágenes por segundo).
PAUSA_VIDEO = 0.03


@st.cache_resource(show_spinner="Cargando el modelo de emociones (la primera vez tarda un rato)...")
def cargar_modelos():
    """
    Carga el modelo de emociones UNA sola vez (la IA de imágenes, FLUX,
    está en internet y no hay que cargarla).

    Streamlit vuelve a ejecutar el script cada vez que se pulsa un botón;
    @st.cache_resource hace que esta función solo se ejecute la primera vez.
    """
    preparar()
    return True


def mostrar_app():
    """Dibuja la página completa y mantiene la cámara en directo. La llama main.py."""
    st.set_page_config(page_title="Espejo Emocional", page_icon="🪞", layout="wide")
    st.title("🪞 Espejo Emocional Generativo")
    st.write("Expresa una emoción delante de la cámara y pulsa el botón: "
             "la IA creará una imagen única que la represente.")

    cargar_modelos()
    iniciar_sesion()

    if not claves_configuradas():
        st.warning("Faltan las claves de Cloudflare en el fichero .env: "
                   "no se podrán generar imágenes (mira .env.ejemplo).")

    columna_camara, columna_imagen = st.columns(2, gap="large")

    with columna_camara:
        st.subheader("📷 Cámara en directo")
        marco_camara = st.empty()  # hueco que se irá rellenando con cada imagen
        pulsado = st.button("📸 Capturar emoción", type="primary", width="stretch")

    with columna_imagen:
        st.subheader("🎨 Imagen generada")
        zona_imagen = st.empty()   # hueco para la imagen, la emoción y el prompt

    if pulsado:
        empezar_generacion()

    bucle_camara(marco_camara, zona_imagen)


# ---------------------------------------------------------------------------
# Datos que se conservan entre ejecuciones del script (memoria de la sesión)
# ---------------------------------------------------------------------------

def iniciar_sesion():
    """Crea, solo la primera vez, los datos que se guardan en la sesión."""
    sesion = st.session_state
    sesion.setdefault("ultimas_fotos", deque(maxlen=config.FOTOS_PARA_PROMEDIAR))
    sesion.setdefault("suavizador", SuavizadorEmociones())
    sesion.setdefault("directo", {"resultado": None, "analizando": False})
    sesion.setdefault("trabajo", None)    # generación en marcha (o None)
    sesion.setdefault("resultado", None)  # último ResultadoEspejo terminado
    sesion.setdefault("aviso", "")        # último aviso (sin cara, error...)


# ---------------------------------------------------------------------------
# Generación (emoción -> prompt -> imagen) en segundo plano
# ---------------------------------------------------------------------------

def empezar_generacion():
    """Se ejecuta al pulsar el botón: lanza la generación en otro hilo."""
    sesion = st.session_state

    if sesion["trabajo"] is not None:
        st.toast("Ya se está generando una imagen, espera a que termine.")
        return
    if not sesion["ultimas_fotos"]:
        st.toast("Espera a que se vea la cámara y vuelve a pulsar.")
        return

    trabajo = {"fase": "Reconociendo la emoción...", "resultado": None,
               "terminado": False, "aviso": ""}
    sesion["trabajo"] = trabajo
    sesion["aviso"] = ""
    fotos = list(sesion["ultimas_fotos"])
    threading.Thread(target=generar, args=(trabajo, fotos), daemon=True).start()


def generar(trabajo, fotos):
    """
    Hace el recorrido completo y va anotando en 'trabajo' por dónde va.
    Se ejecuta en otro hilo, así que NO puede usar funciones de Streamlit:
    solo rellena 'trabajo', y el bucle de la cámara lo muestra.
    """
    try:
        trabajo["fase"] = "Reconociendo la emoción y escribiendo el prompt..."
        resultado = de_fotos_a_prompt(fotos)

        if resultado is None:
            trabajo["aviso"] = ("No se ha detectado ninguna cara. Colócate de frente "
                                "a la cámara, con buena luz, y vuelve a intentarlo.")
            return

        trabajo["resultado"] = resultado  # ya se pueden mostrar emoción y prompt
        trabajo["fase"] = "Generando la imagen (puede tardar)..."
        anadir_imagen(resultado)
    except Exception as error:  # cualquier fallo se muestra en la página
        trabajo["aviso"] = f"Ha ocurrido un error al generar: {error}"
    finally:
        trabajo["terminado"] = True


def recoger_trabajo_terminado():
    """Si la generación ha terminado, guarda su resultado en la sesión."""
    sesion = st.session_state
    trabajo = sesion["trabajo"]
    if trabajo is None or not trabajo["terminado"]:
        return

    if trabajo["resultado"] is not None and trabajo["resultado"].imagen is not None:
        sesion["resultado"] = trabajo["resultado"]
    sesion["aviso"] = trabajo["aviso"]
    sesion["trabajo"] = None


# ---------------------------------------------------------------------------
# Bucle de la cámara en directo
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner="Encendiendo la cámara...")
def obtener_camara():
    """
    Enciende la cámara UNA sola vez y la comparte entre todas las ejecuciones
    del script.

    Por qué: cada vez que se pulsa un botón, Streamlit vuelve a ejecutar el
    script. Si en cada ejecución se apagara y se encendiera la cámara, podría
    pasar que una ejecución la estuviera encendiendo mientras la anterior aún
    la apagaba, y dos hilos tocando la cámara a la vez cierran el programa.
    Así la cámara se queda encendida mientras la aplicación esté abierta.

    El candado ("bloqueo") hace que nunca la lean dos hilos a la vez.
    """
    camara = Camara()
    camara.abrir()
    return {"camara": camara, "bloqueo": threading.Lock()}


def leer_camara_compartida(compartida):
    """Lee una imagen de la cámara compartida, de una en una (con el candado)."""
    with compartida["bloqueo"]:
        return compartida["camara"].leer_fotograma()


def bucle_camara(marco_camara, zona_imagen):
    """
    Lee la cámara continuamente y actualiza la página.
    Cuando se pulsa un botón, Streamlit interrumpe este bucle y vuelve a
    ejecutar el script; el bucle nuevo sigue usando la misma cámara, que
    nunca se apaga ni se vuelve a encender.
    """
    sesion = st.session_state
    estado_mostrado = None  # para repintar la zona de la imagen solo si cambia

    try:
        compartida = obtener_camara()
        ultimo_guardado = 0.0
        while True:
            fotograma = cv2.flip(leer_camara_compartida(compartida), 1)  # efecto espejo

            # Se guarda una copia limpia (sin dibujos) cada cierto tiempo:
            # son las fotos que se usarán al pulsar el botón.
            ahora = time.monotonic()
            if ahora - ultimo_guardado >= config.PAUSA_ENTRE_FOTOS:
                sesion["ultimas_fotos"].append(fotograma.copy())
                ultimo_guardado = ahora

            analizar_en_directo(fotograma)
            dibujar_resultado(fotograma, sesion["directo"]["resultado"])
            marco_camara.image(bgr_a_rgb(fotograma), width="stretch")

            recoger_trabajo_terminado()
            estado_actual = estado_de_la_zona()
            if estado_actual != estado_mostrado:
                pintar_zona_imagen(zona_imagen)
                estado_mostrado = estado_actual

            time.sleep(PAUSA_VIDEO)
    except CamaraError as error:
        marco_camara.error(f"Problema con la cámara: {error}")
        pintar_zona_imagen(zona_imagen)


def analizar_en_directo(fotograma):
    """
    Lanza el análisis de la emoción en directo en otro hilo (para que el vídeo
    no se congele). Se pausa mientras se genera una imagen, para dejarle todo
    el procesador a la IA de imágenes.
    """
    sesion = st.session_state
    directo = sesion["directo"]
    if directo["analizando"] or sesion["trabajo"] is not None:
        return

    directo["analizando"] = True
    suavizador = sesion["suavizador"]

    def analizar(imagen):
        directo["resultado"] = suavizador.actualizar(detectar_emocion(imagen))
        directo["analizando"] = False

    threading.Thread(target=analizar, args=(fotograma.copy(),), daemon=True).start()


# ---------------------------------------------------------------------------
# Zona de la derecha: imagen generada, emoción y prompt
# ---------------------------------------------------------------------------

def estado_de_la_zona():
    """Resumen de lo que hay que mostrar; si no cambia, no se repinta."""
    sesion = st.session_state
    trabajo = sesion["trabajo"]
    if trabajo is not None:
        return ("trabajando", trabajo["fase"], trabajo["resultado"] is not None)
    return ("quieto", id(sesion["resultado"]), sesion["aviso"])


def pintar_zona_imagen(zona_imagen):
    """Dibuja la columna derecha según el momento en que estemos."""
    sesion = st.session_state
    trabajo = sesion["trabajo"]

    with zona_imagen.container():
        if trabajo is not None:
            st.info(f"⏳ {trabajo['fase']}")
            if trabajo["resultado"] is not None:
                mostrar_emocion_y_prompt(trabajo["resultado"])
            return

        if sesion["aviso"]:
            st.warning(sesion["aviso"])

        resultado = sesion["resultado"]
        if resultado is None:
            st.info("Aquí aparecerá la imagen generada. "
                    "Pon una emoción y pulsa «Capturar emoción».")
            return

        imagen = resultado.imagen
        st.image(imagen.imagen, caption=f"Creada por FLUX en {imagen.segundos:.1f} s",
                 width="stretch")
        mostrar_emocion_y_prompt(resultado)
        if imagen.ruta:
            st.caption(f"Guardada en {imagen.ruta}")


def mostrar_emocion_y_prompt(resultado):
    """La emoción detectada y el prompt que ha escrito la IA de texto."""
    emocion = resultado.emocion
    st.markdown(f"**Emoción detectada:** {emocion.emocion_es} · "
                f"{emocion.intensidad:.0f} % ({emocion.nivel})")
    st.markdown("**Prompt:**")
    st.caption(resultado.prompt.texto)
    if resultado.prompt.origen == "reserva":
        st.warning("No se ha podido usar la IA de texto (¿está Ollama abierto?), "
                   "así que se ha usado una escena de reserva.")