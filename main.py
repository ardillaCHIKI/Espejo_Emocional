"""
main.py
-------
Punto de entrada del proyecto Espejo Emocional Generativo.

Uso (desde la carpeta raíz del proyecto, con el entorno virtual activado):
    python main.py

Qué hace: arranca Streamlit, que abre la aplicación en el navegador.
Streamlit vuelve a ejecutar este mismo fichero, y entonces se muestra la
interfaz (espejo/interfaz.py). Por eso hay dos casos más abajo.
"""

import sys

from streamlit import runtime
from streamlit.web import cli as streamlit_cli


def arrancar_streamlit():
    """Lanza 'streamlit run main.py' como si se hubiera escrito en la terminal."""
    sys.argv = [
        "streamlit", "run", __file__,
        # Desactiva la vigilancia de cambios en los ficheros: no hace falta
        # en la aplicación y así consume menos recursos.
        "--server.fileWatcherType", "none",
    ]
    sys.exit(streamlit_cli.main())


if runtime.exists():
    # Caso 2: Streamlit ya está en marcha y está ejecutando este fichero.
    from espejo.interfaz import mostrar_app

    mostrar_app()
elif __name__ == "__main__":
    # Caso 1: se ha lanzado con "python main.py" -> se arranca Streamlit.
    arrancar_streamlit()