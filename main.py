"""
main.py - PUNTO DE ENTRADA DEL PROYECTO
=======================================

Uso (desde la carpeta raíz del proyecto, con el entorno virtual activado):
    python main.py

Qué hace:
    Abre la aplicación web en el navegador. Este fichero se ejecuta DOS veces:

    1ª vez: lo lanzas tú con "python main.py".
            Streamlit todavía no está en marcha -> se arranca Streamlit.
    2ª vez: Streamlit vuelve a ejecutar este mismo fichero por dentro.
            Ahora Streamlit sí está en marcha -> se enseña la página (interfaz.py).

    runtime.exists() es lo que dice en cuál de los dos casos estamos.
"""

import sys

from streamlit import runtime
from streamlit.web import cli as streamlit_cli


def arrancar_streamlit():
    """Hace lo mismo que escribir en la terminal: streamlit run main.py"""
    sys.argv = [
        "streamlit", "run", __file__,
        # No vigilar cambios en los ficheros: en la aplicación no hace falta
        # y así consume menos recursos.
        "--server.fileWatcherType", "none",
    ]
    sys.exit(streamlit_cli.main())


if runtime.exists():
    # 2ª vez: Streamlit ya está en marcha -> enseñar la página.
    from espejo.interfaz import mostrar_app

    mostrar_app()
elif __name__ == "__main__":
    # 1ª vez: lanzado con "python main.py" -> arrancar Streamlit.
    arrancar_streamlit()