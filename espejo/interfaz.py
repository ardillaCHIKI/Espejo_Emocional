"""
interfaz.py - LA APLICACIÓN WEB (Streamlit)
===========================================

Qué hace:
    Dibuja la página web y la mantiene viva:
        - COLUMNA IZQUIERDA: la cámara en directo (con el recuadro de la cara
          y el porcentaje de cada emoción) y el botón "Capturar emoción".
        - COLUMNA DERECHA: la imagen generada, la emoción detectada y el prompt.

    Este fichero solo MUESTRA cosas: el trabajo de verdad lo hacen los otros
    módulos (cámara, detector, orquestador...).

Cómo funciona Streamlit (importante para entender el código):
    - Cada vez que se pulsa un botón, Streamlit vuelve a ejecutar TODO el
      script desde arriba. Por eso:
        * lo que tiene que durar entre ejecuciones se guarda en
          st.session_state (la "memoria" de la sesión);
        * lo que solo se tiene que hacer una vez (cargar el modelo, encender
          la cámara) se marca con @st.cache_resource.
    - st.empty() crea un "hueco" en la página que se puede rellenar una y
      otra vez. Así se consigue el vídeo: se cambia la imagen del hueco
      unas 30 veces por segundo.

Hilos (para que nada se congele):
    - Hilo principal: el bucle de la cámara (lee, dibuja y enseña el vídeo).
    - Hilo del análisis en directo: DeepFace con la imagen actual.
    - Hilo de la generación: emoción -> prompt -> imagen, al pulsar el botón.
    Los hilos secundarios NO pueden usar funciones de Streamlit: solo dejan
    sus resultados en un diccionario y el bucle de la cámara los enseña.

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

# Emoji de cada emoción, solo para decorar la página.
EMOJIS = {
    "happy": "😄", "sad": "😢", "angry": "😠", "surprise": "😲",
    "fear": "😨", "disgust": "🤢", "neutral": "😐",
}

# Estilo visual de la página (CSS). Los colores generales (fondo oscuro,
# botón naranja...) están en .streamlit/config.toml.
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


# ===========================================================================
# 1. LA PÁGINA
# ===========================================================================

def mostrar_app():
    """Dibuja la página completa y arranca el vídeo. La llama main.py."""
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
            marco_camara = st.empty()  # hueco donde irá el vídeo
            pulsado = st.button("📸 Capturar emoción", type="primary", width="stretch")

    with columna_imagen:
        with st.container(border=True):
            st.markdown('<p class="cabecera-columna">🎨 Imagen generada</p>',
                        unsafe_allow_html=True)
            zona_imagen = st.empty()  # hueco para la imagen, la emoción y el prompt

    st.markdown(
        '<p class="pie">🔒 Las fotos de la cámara se analizan en tu ordenador y no se '
        'guardan. A la IA de imágenes solo se le envía el texto del prompt.</p>',
        unsafe_allow_html=True,
    )

    if pulsado:
        empezar_generacion()

    # Este bucle no termina nunca: mantiene el vídeo en marcha hasta que
    # Streamlit lo corta para volver a ejecutar el script (al pulsar el botón).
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


@st.cache_resource(show_spinner="Cargando el modelo de emociones (la primera vez tarda un rato)...")
def cargar_modelos():
    """
    Carga el modelo de emociones UNA sola vez (gracias a @st.cache_resource),
    aunque Streamlit vuelva a ejecutar el script muchas veces.
    """
    preparar()
    return True


def iniciar_sesion():
    """
    Crea, solo la primera vez, los datos que se guardan en la memoria de la
    sesión (st.session_state), para que no se pierdan entre ejecuciones.
    """
    sesion = st.session_state
    sesion.setdefault("ultimas_fotos", deque(maxlen=config.FOTOS_PARA_PROMEDIAR))  # para el botón
    sesion.setdefault("suavizador", SuavizadorEmociones())  # media del vídeo en directo
    sesion.setdefault("directo", {"resultado": None, "analizando": False})  # análisis en directo
    sesion.setdefault("trabajo", None)    # generación en marcha (None si no hay ninguna)
    sesion.setdefault("resultado", None)  # último ResultadoEspejo terminado
    sesion.setdefault("aviso", "")        # último aviso (sin cara, error...)


# ===========================================================================
# 2. LA CÁMARA EN DIRECTO
# ===========================================================================

@st.cache_resource(show_spinner="Encendiendo la cámara...")
def obtener_camara():
    """
    Enciende la cámara UNA sola vez y la comparte entre todas las ejecuciones.

    Por qué: si en cada ejecución del script se apagara y encendiera la
    cámara, una ejecución podría estar encendiéndola mientras la anterior
    la apagaba. Dos hilos tocando la cámara a la vez cierran el programa
    (era el error "Connection error"). Así se queda siempre encendida.

    El candado ("bloqueo") asegura que nunca la lean dos hilos a la vez.
    """
    camara = Camara()
    camara.abrir()
    return {"camara": camara, "bloqueo": threading.Lock()}


def bucle_camara(marco_camara, zona_imagen):
    """
    Bucle infinito del vídeo. En cada vuelta:
        1. lee una imagen de la cámara (en espejo),
        2. cada cierto tiempo guarda una copia para el botón,
        3. lanza el análisis de emociones en directo,
        4. dibuja el recuadro y las barras y enseña la imagen,
        5. actualiza la columna derecha si ha cambiado algo.
    """
    sesion = st.session_state
    estado_mostrado = None  # lo que enseña ahora la columna derecha
    ultimo_guardado = 0.0

    try:
        compartida = obtener_camara()
        while True:
            # 1. Leer la cámara (con el candado) y voltearla como un espejo.
            with compartida["bloqueo"]:
                fotograma = compartida["camara"].leer_fotograma()
            fotograma = cv2.flip(fotograma, 1)

            # 2. Guardar una copia limpia (sin dibujos) cada PAUSA_ENTRE_FOTOS segundos.
            #    Son las fotos que se usarán al pulsar el botón.
            ahora = time.monotonic()
            if ahora - ultimo_guardado >= config.PAUSA_ENTRE_FOTOS:
                sesion["ultimas_fotos"].append(fotograma.copy())
                ultimo_guardado = ahora

            # 3 y 4. Analizar en directo, dibujar y enseñar.
            analizar_en_directo(fotograma)
            dibujar_resultado(fotograma, sesion["directo"]["resultado"])
            marco_camara.image(bgr_a_rgb(fotograma), width="stretch")

            # 5. Repintar la columna derecha SOLO si ha cambiado (si no, parpadearía).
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
    Lanza el análisis de la emoción en otro hilo, para que el vídeo no se
    congele. Solo hay un análisis a la vez, y se pausa mientras se genera
    una imagen para dejarle el procesador libre.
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


# ===========================================================================
# 3. LA GENERACIÓN (al pulsar el botón): emoción -> prompt -> imagen
# ===========================================================================

def empezar_generacion():
    """Se ejecuta al pulsar el botón: lanza la generación en otro hilo."""
    sesion = st.session_state

    if sesion["trabajo"] is not None:
        st.toast("Ya se está generando una imagen, espera a que termine.")
        return
    if not sesion["ultimas_fotos"]:
        st.toast("Espera a que se vea la cámara y vuelve a pulsar.")
        return

    # 'trabajo' es el diccionario donde el hilo va apuntando por dónde va.
    trabajo = {"fase": "Reconociendo la emoción...", "resultado": None,
               "terminado": False, "aviso": ""}
    sesion["trabajo"] = trabajo
    sesion["aviso"] = ""
    fotos = list(sesion["ultimas_fotos"])
    threading.Thread(target=generar, args=(trabajo, fotos), daemon=True).start()


def generar(trabajo, fotos):
    """
    El recorrido completo, en otro hilo. Va anotando en 'trabajo' por dónde va
    y el bucle de la cámara lo enseña en la página.
    """
    try:
        trabajo["fase"] = "Reconociendo la emoción y escribiendo el prompt..."
        resultado = de_fotos_a_prompt(fotos)

        if resultado is None:
            trabajo["aviso"] = ("No se ha detectado ninguna cara. Colócate de frente "
                                "a la cámara, con buena luz, y vuelve a intentarlo.")
            return

        trabajo["resultado"] = resultado  # ya se pueden enseñar la emoción y el prompt
        trabajo["fase"] = "Generando la imagen (puede tardar)..."
        anadir_imagen(resultado)
    except Exception as error:
        # Cualquier fallo (sin internet, sin claves...) se enseña en la página.
        trabajo["aviso"] = f"Ha ocurrido un error al generar: {error}"
    finally:
        trabajo["terminado"] = True  # se ejecuta siempre, haya error o no


def recoger_trabajo_terminado():
    """Si la generación ha terminado, pasa su resultado a la memoria de la sesión."""
    sesion = st.session_state
    trabajo = sesion["trabajo"]
    if trabajo is None or not trabajo["terminado"]:
        return

    resultado = trabajo["resultado"]
    if resultado is not None and resultado.imagen is not None:
        sesion["resultado"] = resultado
    sesion["aviso"] = trabajo["aviso"]
    sesion["trabajo"] = None


# ===========================================================================
# 4. LA COLUMNA DERECHA: imagen generada, emoción y prompt
# ===========================================================================

def estado_de_la_zona():
    """
    Resumen de lo que debería enseñar la columna derecha. El bucle de la
    cámara lo compara con el anterior y solo repinta si ha cambiado.
    """
    sesion = st.session_state
    trabajo = sesion["trabajo"]
    if trabajo is not None:
        return ("trabajando", trabajo["fase"], trabajo["resultado"] is not None)
    return ("quieto", id(sesion["resultado"]), sesion["aviso"])


def pintar_zona_imagen(zona_imagen):
    """Dibuja la columna derecha según el momento: generando, esperando o con imagen."""
    sesion = st.session_state
    trabajo = sesion["trabajo"]

    with zona_imagen.container():
        # Caso 1: se está generando -> pasos de progreso.
        if trabajo is not None:
            mostrar_progreso(trabajo)
            if trabajo["resultado"] is not None:
                mostrar_emocion_y_prompt(trabajo["resultado"])
            return

        if sesion["aviso"]:
            st.warning(sesion["aviso"])

        # Caso 2: todavía no hay ninguna imagen -> hueco vacío con instrucciones.
        resultado = sesion["resultado"]
        if resultado is None:
            st.markdown(
                '<div class="hueco-imagen"><div class="icono">🖼️</div>'
                'Aquí aparecerá la imagen generada.<br>'
                'Pon una emoción y pulsa «Capturar emoción».</div>',
                unsafe_allow_html=True,
            )
            return

        # Caso 3: hay una imagen -> imagen, emoción, prompt y dónde se ha guardado.
        imagen = resultado.imagen
        st.image(imagen.imagen, caption=f"Creada por FLUX en {imagen.segundos:.1f} s",
                 width="stretch")
        mostrar_emocion_y_prompt(resultado)
        if imagen.ruta:
            st.caption(f"💾 Guardada en {imagen.ruta}")


def mostrar_progreso(trabajo):
    """Los dos pasos de la generación: cuál está hecho y cuál en marcha."""
    if trabajo["resultado"] is not None:
        paso_1 = "✅ Emoción reconocida y prompt escrito"
        paso_2 = "⏳ Generando la imagen con FLUX (puede tardar unos segundos)..."
    else:
        paso_1 = "⏳ Reconociendo la emoción y escribiendo el prompt..."
        paso_2 = "⚪ Generar la imagen con FLUX"

    st.markdown(f'<p class="paso-progreso">{paso_1}</p>'
                f'<p class="paso-progreso">{paso_2}</p>', unsafe_allow_html=True)


def mostrar_emocion_y_prompt(resultado):
    """La emoción detectada (con su intensidad) y el prompt de la IA de texto."""
    emocion = resultado.emocion
    emoji = EMOJIS.get(emocion.emocion, "")

    st.markdown(
        f'<span class="chip chip-grande">{emoji} '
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