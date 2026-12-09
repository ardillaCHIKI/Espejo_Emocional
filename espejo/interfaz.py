"""
interfaz.py
-----------
La aplicación web del proyecto, hecha con Streamlit.

Une todas las partes en una sola pantalla:
  1. Botón "Capturar emoción" -> la cámara hace una ráfaga de fotos.
  2. El detector reconoce la emoción (se muestran los porcentajes).
  3. La IA de texto escribe el prompt (se muestra el texto).
  4. La IA de imágenes crea una imagen única (se muestra la imagen).

Este fichero solo se ocupa de MOSTRAR las cosas: el trabajo lo hacen los
demás módulos, a través del orquestador.

No se arranca directamente: se lanza desde la raíz del proyecto con
    python main.py
"""

import streamlit as st

from espejo.camara import CamaraError, bgr_a_rgb, capturar_fotos
from espejo.emociones import traducir
from espejo.orquestador import anadir_imagen, de_fotos_a_prompt, preparar


@st.cache_resource(show_spinner="Cargando los modelos de IA (la primera vez tarda un rato)...")
def cargar_modelos():
    """
    Carga los modelos de emociones y de imágenes UNA sola vez.

    Streamlit vuelve a ejecutar el script cada vez que se pulsa un botón;
    @st.cache_resource hace que esta función solo se ejecute la primera vez.
    """
    preparar()
    return True


def mostrar_app():
    """Dibuja la página completa. Es la función que llama main.py."""
    st.set_page_config(page_title="Espejo Emocional", page_icon="🪞", layout="wide")

    st.title("🪞 Espejo Emocional Generativo")
    st.write(
        "Ponte delante de la cámara, expresa una emoción y pulsa el botón. "
        "La IA reconocerá cómo te sientes y creará una imagen única que lo represente."
    )

    cargar_modelos()

    pulsado = st.button("📸 Capturar emoción", type="primary", width="stretch")
    columna_emocion, columna_imagen = st.columns(2)

    if pulsado:
        capturar_y_generar(columna_emocion, columna_imagen)
    elif "resultado" in st.session_state:
        # Si la página se recarga sin pulsar el botón, se vuelve a mostrar
        # el último resultado (guardado en memoria, no en el disco).
        mostrar_emocion(columna_emocion, st.session_state["foto"], st.session_state["resultado"])
        mostrar_imagen(columna_imagen, st.session_state["resultado"])


def capturar_y_generar(columna_emocion, columna_imagen):
    """Hace todo el recorrido mostrando cada parte en cuanto está lista."""
    st.session_state.pop("resultado", None)

    # 1. Cámara: ráfaga de fotos.
    try:
        with st.spinner("Haciendo las fotos..."):
            fotos = capturar_fotos()
    except CamaraError as error:
        st.error(f"Problema con la cámara: {error}")
        return

    # 2 y 3. Emoción y prompt.
    with st.spinner("Reconociendo la emoción y escribiendo el prompt..."):
        resultado = de_fotos_a_prompt(fotos)

    if resultado is None:
        st.warning(
            "No se ha detectado ninguna cara. Colócate de frente a la cámara, "
            "con buena luz, y vuelve a intentarlo."
        )
        return

    foto = bgr_a_rgb(fotos[-1])
    mostrar_emocion(columna_emocion, foto, resultado)

    # 4. Imagen.
    with columna_imagen:
        with st.spinner("Generando la imagen (puede tardar)..."):
            anadir_imagen(resultado)
    mostrar_imagen(columna_imagen, resultado)

    # Se guarda en la memoria de la sesión para no perderlo al recargar.
    st.session_state["foto"] = foto
    st.session_state["resultado"] = resultado


def mostrar_emocion(columna, foto, resultado):
    """Columna izquierda: la foto, la emoción con sus porcentajes y el prompt."""
    emocion = resultado.emocion

    with columna:
        st.subheader("Tu emoción")
        st.image(foto, caption="Foto analizada (no se guarda en el disco)", width="stretch")
        st.markdown(
            f"### {emocion.emocion_es.capitalize()} · "
            f"{emocion.intensidad:.0f} % ({emocion.nivel})"
        )

        # Una barra por emoción, de mayor a menor porcentaje.
        ordenadas = sorted(emocion.puntuaciones.items(), key=lambda par: par[1], reverse=True)
        for nombre, valor in ordenadas:
            st.progress(min(int(valor), 100), text=f"{traducir(nombre).capitalize()}: {valor:.0f} %")

        st.markdown("**Prompt generado por la IA de texto**")
        st.info(resultado.prompt.texto)
        if resultado.prompt.origen == "reserva":
            st.warning(
                "No se ha podido usar la IA de texto (¿está Ollama abierto?), "
                f"así que se ha usado una escena de reserva. Detalle: {resultado.prompt.aviso}"
            )


def mostrar_imagen(columna, resultado):
    """Columna derecha: la imagen creada por la IA."""
    imagen = resultado.imagen

    with columna:
        st.subheader("Imagen generada")
        st.image(imagen.imagen, caption=f"Creada por la IA en {imagen.segundos:.1f} s",
                 width="stretch")
        if imagen.ruta:
            st.caption(f"Guardada en {imagen.ruta}")