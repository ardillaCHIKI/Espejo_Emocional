# 🪞 Espejo Emocional Generativo

**Tu cara decide qué imagen crea la IA.**

Aplicación que mira tu cara con la webcam, reconoce la emoción que expresas y crea una **imagen única** que la representa. No hay imágenes guardadas de antemano: cada imagen se genera en el momento y es distinta cada vez.

Proyecto final de la asignatura de Inteligencia Artificial Generativa.

<!--
Para poner una captura de la aplicación: guarda una imagen en docs/interfaz.png
y borra estas líneas de comentario y las de abajo.
![Interfaz del Espejo Emocional](docs/interfaz.png)
-->

---

## Qué hace

1. **Expresas una emoción** delante de la cámara.
2. **Pulsas «Capturar emoción».**
3. **La IA crea una imagen** que transmite esa emoción con esa intensidad.

Por ejemplo, si estás *"un poco feliz"* puede salir un gato tomando el sol. Si estás *"muy feliz"*, un perro saltando entre confeti en una fiesta.

---

## Cómo funciona: tres IAs en cadena

```mermaid
flowchart LR
    A[📷 Webcam] --> B[IA 1<br/>DeepFace<br/>reconoce la emoción]
    B -->|"muy feliz (87 %)"| C[IA 2<br/>Llama 3.2 con Ollama<br/>escribe el prompt]
    C -->|"joyful, a dog leaping..."| D[IA 3<br/>FLUX.1 schnell<br/>crea la imagen]
    D --> E[🖼️ Imagen única]
```

| Paso | IA | Dónde se ejecuta | Qué hace |
|---|---|---|---|
| 1 | **DeepFace** | En tu ordenador | Encuentra la cara y da un porcentaje a cada una de las 7 emociones. Para ser más fiable, hace la **media de 5 fotos**. |
| 2 | **Llama 3.2 (3B)** con **Ollama** | En tu ordenador | Escribe el *prompt*, el texto en inglés que describe la escena. En cada imagen elige al azar un tipo de escena y un estilo artístico, para que haya variedad. |
| 3 | **FLUX.1 [schnell]** con **Cloudflare Workers AI** | En internet | Modelo de difusión de 12.000 millones de parámetros. Parte de ruido aleatorio y lo va limpiando, guiado por el prompt, hasta crear una imagen de 1024 × 1024 píxeles. |

### Emociones e intensidad

DeepFace reconoce **7 emociones**: feliz, triste, enfadado, sorprendido, asustado, asqueado y neutral. Todas generan imagen; la neutral se interpreta como calma y equilibrio.

El porcentaje de la emoción se convierte en un nivel de intensidad que cambia la imagen:

| Porcentaje | Nivel |
|---|---|
| hasta 40 % | un poco |
| de 41 % a 75 % | bastante |
| más de 75 % | muy |

### Reglas de contenido

- Solo en **enfadado** y **asqueado** pueden aparecer personas, y nunca enteras: solo manos, siluetas o de espaldas. En el resto de emociones, un filtro descarta los prompts que mencionan personas y pide otro.
- Nunca aparecen caras humanas de cerca, texto escrito, cadáveres, heridas ni violencia extrema.
- Si Ollama no responde, se usa una **escena de reserva** preparada de antemano, para que la aplicación nunca se quede bloqueada.

---

## Privacidad

- Las fotos de la cámara **se analizan en tu ordenador y no se guardan nunca**.
- A internet (Cloudflare) **solo se envía el texto del prompt**, nunca tu cara.
- Las imágenes generadas por la IA se guardan en la carpeta `salidas/`, que no se sube a GitHub.
- Las claves de Cloudflare están en el fichero `.env`, que tampoco se sube a GitHub.

---

## Estructura del proyecto

```
Espejo_Emocional/
├── main.py                    # Punto de entrada: arranca la aplicación web
├── requirements.txt           # Librerías de Python necesarias
├── .env.ejemplo               # Plantilla para las claves de Cloudflare
├── .streamlit/config.toml     # Colores de la interfaz
└── espejo/                    # El código del proyecto
    ├── config.py              # Todos los ajustes en un solo sitio
    ├── camara.py              # Encender, leer y apagar la webcam
    ├── emociones.py           # Datos de las emociones (traducciones, pistas, reglas)
    ├── detector_emociones.py  # IA 1: reconoce la emoción de la cara
    ├── generador_prompt.py    # IA 2: de la emoción al prompt
    ├── generador_imagen.py    # IA 3: del prompt a la imagen
    ├── orquestador.py         # Une los tres pasos en orden
    ├── visualizacion.py       # Dibuja el recuadro y las barras sobre el vídeo
    └── interfaz.py            # La página web (Streamlit)
```

Cada fichero hace **una sola cosa** y empieza con una explicación de qué hace, cómo funciona y quién lo usa.

---

## Instalación (Windows)

### Requisitos previos

- **Python 3.12**
- **Ollama**: descárgalo de [ollama.com](https://ollama.com) e instálalo.
- **Una cuenta gratuita de Cloudflare**: [dash.cloudflare.com](https://dash.cloudflare.com)
- Una webcam.

No hace falta tarjeta gráfica: la IA más pesada (FLUX) se ejecuta en internet.

### 1. Descargar el proyecto y crear el entorno virtual

```
git clone https://github.com/ardillaCHIKI/Espejo_Emocional.git
cd Espejo_Emocional
py -3.12 -m venv .venv
.venv\Scripts\activate
```

### 2. Instalar las librerías

```
pip install -r requirements.txt
pip uninstall -y opencv-contrib-python-headless
pip install opencv-contrib-python
```

Las dos últimas líneas son necesarias porque DeepFace instala una versión de OpenCV sin ventanas, y las pruebas de la cámara las necesitan.

### 3. Descargar el modelo de texto

Con Ollama abierto:

```
ollama pull llama3.2:3b
```

### 4. Poner las claves de Cloudflare

1. En Cloudflare, copia tu **Account ID** y crea un **API Token** con permiso para **Workers AI**.
2. Copia el fichero `.env.ejemplo`, llama a la copia `.env` y escribe en ella tus claves:

```
CLOUDFLARE_ACCOUNT_ID=tu_account_id
CLOUDFLARE_API_TOKEN=tu_token
```

> ⚠️ No compartas nunca el contenido de `.env` ni lo subas a GitHub.

El plan gratuito de Cloudflare permite unas 10.000 *neuronas* al día, que equivalen aproximadamente a 170 imágenes diarias.

---

##  Uso

Desde la carpeta raíz del proyecto, con el entorno virtual activado y Ollama abierto:

```
python main.py
```

Se abre la aplicación en el navegador:

- **A la izquierda**: la cámara en directo, con el recuadro de la cara y el porcentaje de cada emoción.
- **A la derecha**: la imagen generada, la emoción detectada, su intensidad y el prompt que ha escrito la IA.

### Probar cada parte por separado

Cada módulo se puede probar solo, sin abrir la web:

| Comando | Qué prueba |
|---|---|
| `python -m espejo.camara` | Que la webcam funciona (abre una ventana con el vídeo) |
| `python -m espejo.detector_emociones` | El reconocimiento de emociones en directo |
| `python -m espejo.generador_prompt` | Que Ollama escribe un prompt para cada emoción (sin cámara) |
| `python -m espejo.generador_imagen` | Que Cloudflare genera una imagen (sin cámara) |

> Hay que lanzarlos con `python -m` desde la carpeta raíz. Si se usa el botón ▶ de VS Code, Python no encuentra el paquete `espejo`.

---

## Ajustes

Todos los ajustes están en [`espejo/config.py`](espejo/config.py). Algunos útiles:

| Ajuste | Para qué sirve | Valor |
|---|---|---|
| `INDICE_CAMARA` | Qué cámara usar (prueba 1 si tienes varias) | `0` |
| `FOTOS_PARA_PROMEDIAR` | Cuántas fotos se usan para la media | `5` |
| `MODELO_TEXTO` | Modelo de Ollama | `"llama3.2:3b"` |
| `TEMPERATURA_TEXTO` | Creatividad de la IA de texto (0 a 1) | `0.9` |
| `PASOS_FLUX` | Calidad de la imagen (1 a 8; más es más lento) | `4` |
| `GUARDAR_IMAGENES` | Guardar las imágenes generadas en `salidas/` | `True` |

---

## Problemas frecuentes

| Problema | Solución |
|---|---|
| La cámara sale negra o no se abre | Cierra las aplicaciones que puedan estar usándola (Teams, Zoom, Discord...). Si tienes varias cámaras, prueba `INDICE_CAMARA = 1`. |
| `cv2.imshow ... not implemented` | Haz el cambio de OpenCV del paso 2 de la instalación. |
| `PermissionError` al descargar modelos | Ejecuta `set SSLKEYLOGFILE=` en la terminal antes de lanzar el programa. |
| Aviso de «escena de reserva» | Ollama no está abierto o no tiene el modelo: ábrelo y ejecuta `ollama pull llama3.2:3b`. |
| «Faltan las claves de Cloudflare» | Crea el fichero `.env` (paso 4 de la instalación). |
| Error 401 de Cloudflare | El token no es válido o no tiene permiso para Workers AI. |
| Error 429 de Cloudflare | Se ha agotado el uso gratuito del día; vuelve a probar mañana. |
| `ModuleNotFoundError: No module named 'espejo'` | Lánzalo desde la carpeta raíz con `python main.py` o `python -m espejo...`. |

---

## Tecnologías

- **Python 3.12**
- **OpenCV**: webcam y dibujo sobre el vídeo
- **DeepFace** (con TensorFlow): reconocimiento de emociones
- **Ollama** + **Llama 3.2 3B**: IA de texto local
- **FLUX.1 [schnell]** (Black Forest Labs) en **Cloudflare Workers AI**: generación de imágenes
- **Streamlit**: interfaz web
- **Pillow**, **NumPy**, **Requests**, **python-dotenv**