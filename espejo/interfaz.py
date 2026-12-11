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

# Emoji de cada emoción, solo para mostrarlo en la página.
EMOJIS = {
    "happy": "😄", "sad": "😢", "angry": "😠", "surprise": "😲",
    "fear": "😨", "disgust": "🤢", "neutral": "😐",
}

# Estilo visual de la página (CSS): cabecera, pasos, tarjetas, botón...
# Los colores generales (fondo oscuro, naranja...) están en .streamlit/config.toml.
ESTILO_CSS = """
<style>
.block-container {padding-top: 4rem; max-width: 1300px;}
.titulo {font-size: 2.8rem; font-weight: 800; line-height: 1.15; margin: 0;}
.texto-degradado {
    background: linear-gradient(90deg, #FF8A5B, #F2C14E 50%, #7B93FF);
    -webkit-background-clip: text; background-clip: text; color: transparent;
}
.subtitulo {color: #C9CBE0; font-size: 1.15rem; margin: .4rem 0 0 0;}
.pasos {display: flex; gap: .6rem; flex-wrap: wrap; margin: 1rem 0 1.6rem 0;}
.paso {
    background: #1F2240; border: 1px solid #2B2E4F; border-radius: 999px;
    padding: .35rem 1rem; color: #F6F3EE; font-size: .95rem;
}
.paso b {color: #FF8A5B;}
.cabecera-columna {font-size: 1.25rem; font-weight: 700; margin: 0 0 .6rem 0;}
[data-testid="stImage"] img {border-radius: 14px;}
.chip {
    display: inline-block; background: #2B2E4F; border-radius: 999px;
    padding: .4rem 1rem; font-weight: 600; margin: .5rem 0;
}
.chip-grande {font-size: 1.3rem; padding: .5rem 1.2rem; background: #FF8A5B; color: #14162B;}
.hueco-imagen {
    border: 2px dashed #2B2E4F; border-radius: 16px; padding: 5rem 1.5rem;
    text-align: center; color: #8E92B0;
}
.hueco-imagen .icono {font-size: 3.5rem; margin-bottom: .6rem;}
.paso-progreso {font-size: 1.05rem; margin: .35rem 0;}
.pie {color: #8E92B0; font-size: .85rem; text-align: center; margin-top: 1.5rem;}
.stButton button {padding: .8rem; border-radius: 12px;}
.stButton button p {font-size: 1.2rem; font-weight: 700;}
</style>
"""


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
    st.markdown(ESTILO_CSS, unsafe_allow_html=True)
    mostrar_cabecera()

    cargar_modelos()
    iniciar_sesion()

    if not claves_configuradas():
        st.warning("Faltan las claves de Cloudflare en el fichero .env: "
                   "no se podrán generar imágenes (mira .env.ejemplo).")

    columna_camara, columna_imagen = st.columns(2, gap="large")

    with columna_camara:
        with st.container(border=True):
            st.markdown('<p class="cabecera-columna">📷 Cámara en directo</p>',
                        unsafe_allow_html=True)
            marco_camara = st.empty()   # hueco que se irá rellenando con cada imagen
            pulsado = st.button("📸 Capturar emoción", type="primary", width="stretch")

    with columna_imagen:
        with st.container(border=True):
            st.markdown('<p class="cabecera-columna">🎨 Imagen generada</p>',
                        unsafe_allow_html=True)
            zona_imagen = st.empty()    # hueco para la imagen, la emoción y el prompt

    st.markdown(
        '<p class="pie">🔒 Las fotos de la cámara se analizan en tu ordenador y no se '
        'guardan. A la IA de imágenes solo se le envía el texto del prompt.</p>',
        unsafe_allow_html=True,
    )

    if pulsado:
        empezar_generacion()

    bucle_camara(marco_camara, zona_imagen)


def mostrar_cabecera():
    """Título, subtítulo y los tres pasos para usar la aplicación."""
    st.markdown(
        """
        <div class="titulo">🪞 <span class="texto-degradado">Espejo Emocional Generativo</span></div>
        <div class="subtitulo">Tu cara decide qué imagen crea la IA.</div>
        <div class="pasos">
            <span class="paso"><b>1</b> · Expresa una emoción</span>
            <span class="paso"><b>2</b> · Pulsa «Capturar emoción»</span>
            <span class="paso"><b>3</b> · La IA crea una imagen única</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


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
            mostrar_progreso(trabajo)
            if trabajo["resultado"] is not None:
                mostrar_emocion_y_prompt(trabajo["resultado"])
            return

        if sesion["aviso"]:
            st.warning(sesion["aviso"])

        resultado = sesion["resultado"]
        if resultado is None:
            st.markdown(
                '<div class="hueco-imagen"><div class="icono">🖼️</div>'
                'Aquí aparecerá la imagen generada.<br>'
                'Pon una emoción y pulsa «Capturar emoción».</div>',
                unsafe_allow_html=True,
            )
            return

        imagen = resultado.imagen
        st.image(imagen.imagen, caption=f"Creada por FLUX en {imagen.segundos:.1f} s",
                 width="stretch")
        mostrar_emocion_y_prompt(resultado)
        if imagen.ruta:
            st.caption(f"💾 Guardada en {imagen.ruta}")


def mostrar_progreso(trabajo):
    """Los dos pasos de la generación, marcando cuál está hecho y cuál en marcha."""
    emocion_lista = trabajo["resultado"] is not None
    paso_1 = ("✅ Emoción reconocida y prompt escrito" if emocion_lista
              else "⏳ Reconociendo la emoción y escribiendo el prompt...")
    paso_2 = ("⏳ Generando la imagen con FLUX (puede tardar unos segundos)..."
              if emocion_lista else "⚪ Generar la imagen con FLUX")
    st.markdown(f'<p class="paso-progreso">{paso_1}</p>'
                f'<p class="paso-progreso">{paso_2}</p>', unsafe_allow_html=True)


def mostrar_emocion_y_prompt(resultado):
    """La emoción detectada y el prompt que ha escrito la IA de texto."""
    emocion = resultado.emocion
    st.markdown(
        f'<span class="chip chip-grande">{EMOJIS.get(emocion.emocion, "")} '
        f'{emocion.emocion_es.capitalize()} · {emocion.nivel}</span>',
        unsafe_allow_html=True,
    )
    st.progress(min(int(emocion.intensidad), 100),
                text=f"Intensidad: {emocion.intensidad:.0f} %")
    with st.expander("📝 Ver el prompt que ha escrito la IA de texto"):
        st.write(resultado.prompt.texto)
    if resultado.prompt.origen == "reserva":
        st.warning("No se ha podido usar la IA de texto (¿está Ollama abierto?), "
                   "así que se ha usado una escena de reserva.")