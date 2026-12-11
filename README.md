# TutorIA — Sistema Tutor Inteligente de Python

**TutorIA** es una aplicación de escritorio desarrollada en Python que ayuda a estudiantes a practicar programación mediante ejercicios adaptativos, asistencia conversacional y evaluación automatizada de soluciones. Combina una interfaz construida con **PySide6**, un tutor basado en modelos de lenguaje (**LangChain + Groq**), un módulo de **reconocimiento de emociones** con cámara web (**TensorFlow/Keras + OpenCV**) y un sistema de **lógica difusa Mamdani** implementado con **scikit-fuzzy** para valorar el desempeño y administrar la progresión académica.

> **Estado:** proyecto académico en desarrollo. Este documento describe la versión funcional diseñada durante el desarrollo del proyecto, incluyendo los módulos de progresión, lógica difusa y reconocimiento de emociones añadidos posteriormente a la versión inicial del repositorio. Algunos nombres o rutas pueden variar si aún no se han incorporado todos los cambios a tu rama local.

## Índice

1. [Objetivo](#objetivo)
2. [Características](#características)
3. [Niveles de aprendizaje](#niveles-de-aprendizaje)
4. [Tecnologías](#tecnologías)
5. [Arquitectura](#arquitectura)
6. [Estructura del proyecto](#estructura-del-proyecto)
7. [Requisitos previos](#requisitos-previos)
8. [Instalación y configuración](#instalación-y-configuración)
9. [Ejecución](#ejecución)
10. [Uso de la aplicación](#uso-de-la-aplicación)
11. [Evaluación del código](#evaluación-del-código)
12. [Reconocimiento de emociones](#reconocimiento-de-emociones)
13. [Sistema de lógica difusa](#sistema-de-lógica-difusa)
14. [Progresión de niveles](#progresión-de-niveles)
15. [Componentes principales](#componentes-principales)
16. [Pruebas y validación](#pruebas-y-validación)
17. [Privacidad y seguridad](#privacidad-y-seguridad)

## Objetivo

Diseñar un tutor inteligente que permita aprender Python de manera progresiva y personalizada. La aplicación busca que el alumno **resuelva los problemas por sí mismo**, reciba orientación cuando la solicite y avance a un nivel superior cuando su desempeño sea suficiente.

Objetivos específicos:

- Proponer ejercicios adecuados al nivel actual del alumno.
- Proporcionar ayudas breves sin revelar prematuramente las soluciones.
- Comprobar la sintaxis, ejecutar código y mostrar su salida.
- Revisar las soluciones con un agente de IA y entregar retroalimentación.
- Medir el tiempo invertido, los errores cometidos y las ayudas solicitadas.
- Estimar la emoción predominante del alumno durante cada ejercicio mediante la cámara web.
- Transformar esas métricas en una puntuación mediante lógica difusa.
- Decidir de forma controlada cuándo ascender, mantenerse o descender de nivel.

## Características

- **Interfaz gráfica:** editor de código, descripción del ejercicio, consola de salida, botón de compilación, botón Run, chat Help y vista de la cámara.
- **Tutor conversacional:** ejercicios generados por IA con instrucciones diferentes según el nivel.
- **Ayuda contextual:** el alumno puede plantear preguntas relacionadas con el ejercicio; la respuesta se presenta progresivamente mediante streaming.
- **Revisión automática:** `ReviewWorker` solicita al modelo una evaluación estructurada de la solución después de una ejecución sin excepciones.
- **Estadísticas de aprendizaje:** cronómetro, contador de errores y contador de preguntas realizadas al agente.
- **Reconocimiento de emociones en tiempo real:** una red neuronal convolucional clasifica la expresión facial en siete emociones mientras el alumno trabaja. Todo se procesa localmente y no se guarda ninguna imagen.
- **Emoción predominante por ejercicio:** al terminar un ejercicio, el veredicto indica la emoción que más tiempo estuvo presente y la tendencia general (negativa, neutra o positiva).
- **Inferencia difusa Mamdani:** 81 reglas sobre tiempo, errores, ayudas y emoción para producir una puntuación de desempeño.
- **Progresión adaptativa:** decisión de nivel al completar bloques de dos ejercicios correctos.
- **Veredicto en Markdown:** el resultado de la revisión, estadísticas, emoción y evaluación difusa aparecen en el mismo diálogo.
- **Chat por ejercicio:** al generar otro problema, se limpia el historial visible de ayuda, se restablece el mensaje de bienvenida y se inicia un nuevo contexto conversacional.

## Niveles de aprendizaje

| Nivel | Contenidos | Restricciones y enfoque |
|---|---|---|
| **Básico** | Variables, tipos de datos, `print()`, operaciones, comparaciones, `if`/`elif`/`else` y bucles sencillos | Sin `input()`, listas, diccionarios ni funciones definidas por el alumno. Ejercicios breves con datos definidos en variables. |
| **Intermedio** | `input()`, conversiones de tipos, listas, tuplas, conjuntos, diccionarios, acumuladores, funciones y excepciones básicas | Problemas de varios pasos que combinan estructuras de programación. |
| **Avanzado** | Búsqueda binaria, sumas de prefijos (*prefix sum*), *two pointers*, *sliding window*, recursividad, pilas, colas y algoritmos de ordenamiento | Se prioriza implementar y razonar los algoritmos, en lugar de sustituirlos por funciones integradas. |

El nivel se administra desde la aplicación mediante `LevelProgressionManager`. El modelo de lenguaje no puede modificarlo por su cuenta.

## Tecnologías

| Tecnología | Uso |
|---|---|
| **Python 3.12+** | Lenguaje principal |
| **PySide6 / Qt** | Interfaz gráfica de escritorio |
| **LangChain** | Construcción del agente tutor y revisión estructurada |
| **LangGraph / InMemorySaver** | Historial y contexto de conversación en memoria |
| **Groq / ChatGroq** | Inferencia del modelo de lenguaje |
| **TensorFlow / Keras** | Red neuronal para reconocimiento de emociones (ResNet50V2 con transfer learning) |
| **OpenCV (`opencv-python<5`)** | Captura de la cámara y detección de rostros (clasificador Haar) |
| **scikit-fuzzy** | Funciones de pertenencia, reglas y control difuso |
| **NumPy** | Universos de discurso y arreglos numéricos |
| **SciPy y NetworkX** | Dependencias empleadas por el sistema difuso |
| **Pydantic** | Esquema tipado de la revisión del código |
| **python-dotenv** | Configuración mediante variables de entorno |
| **uv** | Gestión de dependencias, entorno y ejecución |

El modelo de Groq se configura en `TutorAgent.py`. La versión de código revisada utiliza `openai/gpt-oss-120b`; el identificador y la disponibilidad pueden modificarse en la configuración local.

> **Nota sobre OpenCV:** la serie 5.x de OpenCV ya no incluye `CascadeClassifier`, que se utiliza para detectar rostros. Por eso el proyecto fija `opencv-python<5`. Si aparecen advertencias o cierres inesperados al combinarlo con PySide6, puede usarse `opencv-python-headless<5`, que no incluye su propio Qt.

## Arquitectura

TutorIA separa la interfaz gráfica, la interacción con el agente, el reconocimiento de emociones y la evaluación del desempeño.

```mermaid
flowchart TD
    A[Alumno] --> B["MainWindow / PySide6"]
    B --> C[CodeEditor]
    B --> D[ChatBotChat]
    D --> E[StreamWorker]
    E --> F["TutorAgent / Groq"]
    C --> G[Compilar y ejecutar]
    G --> H[ReviewWorker]
    H --> I[Revisión estructurada con IA]
    I --> J{Solución correcta?}
    J -->|No| K[Retroalimentación y nuevo intento]
    J -->|Sí| L["Estadísticas: tiempo, errores y ayudas"]
    B --> CAM[CameraWidget]
    CAM --> MON["MonitorEmocion (hilo en segundo plano)"]
    MON --> EMO["Distribución de emociones del ejercicio"]
    L --> M[FuzzyLevelEvaluator]
    EMO --> M
    M --> N[LevelProgressionManager]
    N --> O["ResultDialog: veredicto Markdown"]
    O --> P["Nuevo ejercicio / actualización de nivel"]
    P --> B
```

**Responsabilidades:**

- **`MainWindow`:** coordina los eventos de la interfaz y el estado del ejercicio.
- **`TutorAgent`:** genera problemas, responde preguntas y solicita revisiones estructuradas.
- **`StreamWorker`:** procesa respuestas del tutor en segundo plano para no bloquear la interfaz durante el streaming.
- **`ReviewWorker`:** realiza la solicitud de revisión del código sin bloquear el hilo principal de Qt.
- **`CameraWidget`:** muestra la cámara en vivo, el recuadro del rostro y la emoción actual.
- **`MonitorEmocion`:** lee la cámara, detecta el rostro y clasifica la emoción en un hilo aparte; acumula cuánto tiempo estuvo presente cada emoción.
- **`FuzzyLevelEvaluator`:** convierte tiempo, errores, ayudas y emoción en una puntuación de desempeño.
- **`LevelProgressionManager`:** aplica las reglas de ascenso, permanencia y descenso.
- **`ResultDialog`:** muestra la revisión, estadísticas, emoción predominante y resultado de progresión.

## Estructura del proyecto

Estructura orientativa, combinando los archivos existentes en la versión base con los módulos añadidos durante el desarrollo:

```text
TutorIA/
├── main.py
├── pyproject.toml
├── uv.lock
├── .python-version
├── .env.example
├── .gitignore
├── README.md
└── src/
    └── tutoria/
        ├── __init__.py
        ├── gui/
        │   ├── VentanaPrincipal.py
        │   ├── components/
        │   │   ├── MainWindow.py
        │   │   ├── CameraWidget.py
        │   │   ├── DigitalChronometer.py
        │   │   ├── CustomCounter.py
        │   │   ├── ResultDialog.py
        │   │   ├── ChatBotChat.py
        │   │   ├── CustomButton.py
        │   │   ├── code_editor/
        │   │   │   ├── CodeEditor.py
        │   │   │   └── LineNumberArea.py
        │   │   └── chatbot_chat/
        │   │       ├── BotMessage.py
        │   │       ├── UserMessage.py
        │   │       ├── ChatMessage.py
        │   │       ├── ChatInput.py
        │   │       ├── BubbleFrame.py
        │   │       ├── Bubbletext.py
        │   │       └── CircleAvatar.py
        │   ├── assets/
        │   │   └── icons/
        │   └── styles/
        │       └── styles.qss
        └── services/
            ├── tutor_agent/
            │   ├── ReviewCode.py
            │   ├── agent/
            │   │   └── TutorAgent.py
            │   ├── prompts/
            │   │   └── TutorPrompt.py
            │   └── threads/
            │       ├── ReviewWorker.py
            │       └── StreamWorker.py
            ├── fuzzy_system/
            │   ├── FuzzyLevelEvaluator.py
            │   ├── LevelProgressionManager.py
            │   └── test.py
            └── emotion_reconocer/
                ├── emociones_tutor.py
                ├── class_names.json
                └── modelo_emociones.keras   # NO está en el repositorio (ver más abajo)
```

> La ubicación real del editor en el proyecto base es `gui/components/code_editor/CodeEditor.py`. Si alguna ruta de importación difiere, debe prevalecer la estructura de tu repositorio local.

## Requisitos previos

- Python **3.12 o superior**.
- [uv](https://docs.astral.sh/uv/) instalado.
- Conexión a Internet para consultar el modelo de IA.
- Credenciales de Groq habilitadas para el modelo configurado.
- **Cámara web** (opcional): sin ella la aplicación funciona igual, pero sin el análisis de emociones.
- Archivo del modelo de emociones (`modelo_emociones.keras`), que se descarga aparte (ver la instalación).
- Sistema operativo capaz de ejecutar PySide6 (el desarrollo se ha realizado en Linux y también se ha ejecutado en macOS; en macOS hay que conceder el permiso de cámara a la terminal o al editor desde el que se ejecute).

## Instalación y configuración

### 1. Clonar el repositorio

```bash
git clone <URL_DEL_REPOSITORIO>
cd TutorIA
```

Sustituye `<URL_DEL_REPOSITORIO>` por la dirección de tu repositorio.

### 2. Instalar las dependencias

```bash
uv sync
```

Si tu `pyproject.toml` aún no incorpora el sistema difuso ni el reconocimiento de emociones, agrégalos con:

```bash
uv add numpy scipy networkx scikit-fuzzy
uv add tensorflow "opencv-python<5"
```

Esto actualiza `pyproject.toml`, genera o actualiza `uv.lock` y sincroniza las dependencias del entorno virtual administrado por `uv`.

### 3. Descargar el modelo de emociones

El archivo del modelo supera el límite de tamaño de GitHub, por lo que **no está incluido en el repositorio** (los archivos `*.keras` están en `.gitignore`).

1. Descárgalo desde: **`<ENLACE_DE_DESCARGA>`**
2. Colócalo con este nombre exacto en:

```text
src/tutoria/services/emotion_reconocer/modelo_emociones.keras
```

`class_names.json` (el orden de las clases del modelo) sí está en el repositorio, en la misma carpeta.

Si el modelo no está, la cámara muestra el error en su recuadro y el resto de la aplicación sigue funcionando con normalidad.

> Para compartir el modelo con un tamaño menor, puede guardarse sin el estado del optimizador, que no es necesario para predecir:
>
> ```python
> import keras
> m = keras.models.load_model("modelo_emociones.keras", compile=False)
> m.save("modelo_emociones_ligero.keras")
> ```

### 4. Configurar las credenciales

Crea un archivo `.env` en la raíz a partir del ejemplo:

```bash
cp .env.example .env
```

Configura la variable utilizada por `langchain-groq`:

```dotenv
GROQ_API_KEY=tu_clave_de_groq
```

> **Importante:** si el `.env.example` de tu copia contiene solamente `API_KEY`, actualízalo para usar `GROQ_API_KEY` o adapta explícitamente el código que crea `ChatGroq`. `ChatGroq` espera normalmente `GROQ_API_KEY`.

**Nunca** subas el archivo `.env` ni claves reales al repositorio. Comprueba que `.gitignore` excluya `.env`.

### 5. Verificar las dependencias

```bash
uv run python -c "import PySide6, skfuzzy, scipy, networkx, cv2, tensorflow; print('Dependencias correctas')"
```

Para comprobar que OpenCV incluye el detector de rostros:

```bash
uv run python -c "import cv2; print(cv2.__version__, hasattr(cv2, 'CascadeClassifier'))"
```

Debe mostrar una versión `4.x` y `True`.

## Ejecución

Desde la raíz del proyecto:

```bash
uv run python main.py
```

El punto de entrada `main.py` utiliza `VentanaPrincipal`, que configura la aplicación Qt, aplica los estilos QSS y crea `MainWindow`.

**Nota sobre el directorio de trabajo:** la versión base carga `styles.qss` mediante una ruta relativa; ejecuta el comando desde la raíz de TutorIA para que el archivo se encuentre correctamente.

## Uso de la aplicación

1. **Iniciar:** TutorIA genera un problema básico y comienza a medir el tiempo. La primera vez que se abre, aparece un aviso breve sobre el uso de la cámara; si se acepta, la preferencia se recuerda y la cámara se enciende sola en los siguientes arranques.
2. **Escribir:** el alumno programa su solución en el editor.
3. **Compilar:** el botón **Compilar** verifica errores de sintaxis y habilita **Run** cuando corresponde.
4. **Ejecutar:** **Run** ejecuta el programa y muestra la salida o el error.
5. **Ingresar datos:** en intermedio y avanzado, los ejercicios pueden usar `input()`. La integración con Qt solicita los valores mediante un diálogo de entrada.
6. **Solicitar ayuda:** **Help** abre un chat para hacer preguntas sobre el ejercicio. Las preguntas aceptadas se contabilizan como ayudas.
7. **Revisar:** tras una ejecución sin excepciones se inicia `ReviewWorker` para evaluar la solución.
8. **Consultar resultados:** al resolverse correctamente se detiene el cronómetro y aparecen las estadísticas, la emoción predominante y la puntuación difusa dentro del veredicto.
9. **Continuar:** al cerrar el resultado se presenta otro problema; el chat se limpia, recupera su mensaje predeterminado y el conteo de emociones se reinicia.
10. **Cambiar de nivel:** al completar dos ejercicios correctos, `LevelProgressionManager` evalúa el promedio y determina la progresión.

La cámara puede apagarse en cualquier momento con el botón situado bajo su vista, y volver a activarse cuando se desee.

## Evaluación del código

La revisión considera el **enunciado**, el **código del alumno** y la **salida obtenida**.

`ReviewCode` define una respuesta estructurada con estos campos:

| Campo | Tipo | Descripción |
|---|---|---|
| `salida_esperada` | `str` | Resultado que debería producir una solución correcta |
| `es_correcto` | `bool` | Indica si el tutor considera correcta la solución |
| `comentarios` | `str` | Retroalimentación en Markdown |

El flujo es:

```text
Código del alumno
    ↓
Verificación de sintaxis
    ↓
Ejecución del programa
    ↓
ReviewWorker → TutorAgent.review_code()
    ↓
ReviewCode(salida_esperada, es_correcto, comentarios)
    ├── Incorrecto → retroalimentación y nuevo intento
    └── Correcto → detener tiempo y evaluar desempeño
```

**Alcance:** la revisión realizada por el modelo es una evaluación asistida por IA, no una demostración formal de corrección. Es recomendable añadir pruebas unitarias y casos de prueba ocultos para mejorar su confiabilidad.

## Reconocimiento de emociones

El módulo estima la expresión facial del alumno mientras resuelve cada ejercicio y la incorpora como una señal adicional al sistema difuso.

### Flujo

```mermaid
flowchart LR
    CAM[Cámara] --> DET["Detección de rostro (OpenCV, Haar)"]
    DET --> CNN["CNN ResNet50V2, 112x112"]
    CNN --> SUA["Promedio de las últimas 6 predicciones"]
    SUA --> CON["Conteo de emociones del ejercicio"]
    CON --> DIS["Distribución: neutral 0.7, angry 0.3, ..."]
    DIS --> FUZ[FuzzyLevelEvaluator]
```

1. **Captura y detección:** `MonitorEmocion` lee la cámara en un hilo aparte y localiza el rostro más grande con un clasificador Haar de OpenCV.
2. **Clasificación:** el recorte se reescala a 112×112 y se pasa por la red. Se promedian la imagen y su reflejo horizontal (*test-time augmentation*).
3. **Suavizado:** se promedian las últimas 6 predicciones para evitar que la etiqueta cambie constantemente.
4. **Acumulación:** el análisis se ejecuta 2 veces por segundo y se cuenta cuánto tiempo estuvo presente cada emoción durante el ejercicio. La vista previa de la cámara se actualiza a unos 15 cuadros por segundo de forma independiente.
5. **Entrada al sistema difuso:** al terminar el ejercicio se obtiene la **distribución** de emociones (proporción del tiempo de cada una). Se exige un mínimo de 10 análisis (unos 5 segundos con rostro detectado); si hubo menos, la emoción no se usa y el sistema se comporta como si fuera neutra.

Se usa la distribución completa y no solo la emoción dominante porque, mientras se programa, la expresión casi siempre es neutra; de este modo, un 30 % de enojo o tristeza sí se refleja en el resultado.

### Modelo

| Aspecto | Detalle |
|---|---|
| **Dataset** | FER-2013 (~28 700 imágenes de entrenamiento y 7 178 de prueba, 48×48 en escala de grises) |
| **Clases** | `angry`, `disgust`, `fear`, `happy`, `neutral`, `sad`, `surprise` |
| **Arquitectura** | ResNet50V2 preentrenada en ImageNet (transfer learning), con cabeza densa de 256 neuronas y *dropout* |
| **Entrada** | 112×112 en 3 canales (las imágenes se reescalan) |
| **Entrenamiento** | Dos fases: cabeza con el modelo base congelado (8 épocas) y ajuste fino completo con AdamW y decaimiento coseno (hasta 40 épocas con parada anticipada) |
| **Regularización** | *Data augmentation* moderado (giro, zoom, desplazamiento, brillo, contraste, volteo y *cutout*), *label smoothing* 0.1 y pesos de clase suavizados |

### Resultados

Medidos sobre la partición de prueba de FER-2013 (7 178 imágenes), que no se utilizó para entrenar:

| Métrica | Resultado |
|---|---|
| Accuracy global | **68.8 %** (69.3 % con *test-time augmentation*) |

| Emoción | Acierto |
|---|---:|
| Felicidad (`happy`) | 87.0 % |
| Sorpresa (`surprise`) | 83.6 % |
| Neutro (`neutral`) | 75.8 % |
| Disgusto (`disgust`) | 63.1 % |
| Enojo (`angry`) | 57.7 % |
| Tristeza (`sad`) | 53.8 % |
| Miedo (`fear`) | 49.5 % |

Estas cifras están en el rango habitual de una red entrenada con FER-2013, un conjunto con etiquetas ruidosas en el que incluso las personas coinciden solo en torno al 65 % de las veces. Las emociones negativas son las más difíciles de distinguir entre sí, por lo que el sistema difuso las agrupa en una sola categoría.

### Valor emocional de cada emoción

Para integrar la emoción al sistema difuso, cada clase tiene un **valor emocional** de 0 (muy negativa) a 10 (muy positiva). La entrada al sistema es el promedio de esos valores ponderado por el tiempo de cada emoción.

| Emoción | Valor | Grupo |
|---|---:|---|
| `happy` | 9.0 | Positiva |
| `surprise` | 7.0 | Positiva (menor que `happy`, por ser más ambigua) |
| `neutral` | 5.0 | Neutra |
| `sad` | 2.5 | Negativa |
| `fear` | 2.0 | Negativa |
| `angry` | 1.5 | Negativa |
| `disgust` | 1.5 | Negativa |

Ejemplo: 70 % neutra y 30 % enojo equivale a `0.7 × 5.0 + 0.3 × 1.5 = 3.95`.

### Integración con la aplicación

- `MonitorEmocion.reiniciar_conteo()` se llama al generar cada ejercicio nuevo, para que la emoción de un ejercicio no se mezcle con la del siguiente.
- `MonitorEmocion.distribucion()` devuelve las proporciones por clase y `MonitorEmocion.muestras` el número de análisis acumulados.
- `CameraWidget` se enciende automáticamente al abrir la ventana (tras aceptar el aviso de privacidad la primera vez) y se apaga al cerrar la aplicación.
- `ResultDialog.mostrar_emocion()` presenta la emoción predominante, la tendencia general y, si superan el 15 % del tiempo, otras emociones detectadas.

```python
from tutoria.services.emotion_reconocer.emociones_tutor import MonitorEmocion

monitor = MonitorEmocion()
monitor.start()

# ... el alumno trabaja ...

distribucion = monitor.distribucion() if monitor.muestras >= 10 else None
print(distribucion)    # {'neutral': 0.72, 'angry': 0.20, 'happy': 0.08}

monitor.stop()
```

## Sistema de lógica difusa

La clase `FuzzyLevelEvaluator` utiliza un **sistema de inferencia Mamdani** con cuatro entradas y una salida.

### Entradas

| Variable | Universo | Etiquetas lingüísticas |
|---|---:|---|
| Tiempo | 0–30 minutos | Rápido, normal, lento |
| Errores | 0–10 | Pocos, moderados, muchos |
| Ayudas | 0–10 | Pocas, moderadas, muchas |
| Emoción (valor emocional) | 0–10 | Negativa, neutra, positiva |

Valores superiores al máximo del universo se limitan al máximo para fines del cálculo actual; no se descartan las métricas originales mostradas en la interfaz.

### Salida

| Variable | Universo | Etiquetas lingüísticas |
|---|---:|---|
| Desempeño | 0–100 | Bajo, medio, alto |

### Funciones de pertenencia

La implementación utiliza funciones **trapezoidales** para las categorías extremas y **triangulares** para los valores intermedios:

```python
# Tiempo
rapido = [0, 0, 3, 7]        # trapmf
normal = [4, 9, 15]          # trimf
lento  = [12, 16, 30, 30]    # trapmf

# Errores
pocos     = [0, 0, 1, 3]     # trapmf
moderados = [1, 4, 7]        # trimf
muchos    = [5, 8, 10, 10]   # trapmf

# Ayudas
pocas     = [0, 0, 1, 3]     # trapmf
moderadas = [1, 4, 7]        # trimf
muchas    = [5, 8, 10, 10]   # trapmf

# Emoción (valor emocional)
negativa = [0, 0, 2, 4.5]    # trapmf
neutra   = [3.5, 5, 6.5]     # trimf
positiva = [5.5, 8, 10, 10]  # trapmf

# Desempeño (salida)
bajo  = [0, 0, 40]           # trimf
medio = [30, 50, 70]         # trimf
alto  = [60, 100, 100]       # trimf
```

Los números anteriores son **parámetros de diseño**, sujetos a calibración. `fuzz.trapmf` requiere exactamente cuatro puntos y `fuzz.trimf` requiere tres.

### Base de reglas

Se consideran tres etiquetas para cada una de las cuatro entradas:

\[
3 \times 3 \times 3 \times 3 = 81 \text{ reglas}
\]

Las reglas se generan programáticamente en `FuzzyLevelEvaluator._tabla_reglas()` a partir de una **base de puntos**:

| Etiqueta | Puntos |
|---|---:|
| Rápido, pocos errores, pocas ayudas | 2 |
| Normal, moderados, moderadas | 1 |
| Lento, muchos errores, muchas ayudas | 0 |

La **base** es la suma de los puntos de tiempo, errores y ayudas (de 0 a 6). Sin considerar la emoción, la base determina el desempeño: de 0 a 2 es **bajo**, de 3 a 4 es **medio** y de 5 a 6 es **alto**.

La **emoción solo modula** ese resultado en la frontera entre medio y alto, porque es una señal débil (el modelo acierta en torno al 69 %):

- **Emoción positiva:** si la base es 4 o más, suma un punto (un desempeño medio al límite pasa a alto).
- **Emoción negativa:** si la base es 5 o más, resta un punto (un desempeño alto justo pasa a medio).
- **Emoción neutra:** no cambia nada.

Resumen de las 81 reglas:

| Base | Emoción negativa | Emoción neutra | Emoción positiva |
|---:|---|---|---|
| 0 | bajo | bajo | bajo |
| 1 | bajo | bajo | bajo |
| 2 | bajo | bajo | bajo |
| 3 | medio | medio | medio |
| 4 | medio | medio | **alto** |
| 5 | **medio** | alto | alto |
| 6 | alto | alto | alto |

Solo 13 de las 81 reglas dan un resultado distinto al que darían sin la emoción, y con emoción neutra o sin datos de cámara el sistema se comporta exactamente igual que la versión de tres entradas. La emoción nunca baja por sí sola a un alumno al nivel "bajo".

Las constantes que gobiernan este efecto están al inicio de `FuzzyLevelEvaluator.py` (`PENALIZACION_NEGATIVA`, `UMBRAL_PENALIZACION`, `BONUS_POSITIVO`, `UMBRAL_BONUS`) y pueden ajustarse para dar más o menos peso a la emoción.

Ejemplos de reglas:

- **SI** tiempo es rápido **Y** errores son pocos **Y** ayudas son pocas **Y** emoción es neutra, **ENTONCES** desempeño es alto.
- **SI** tiempo es normal **Y** errores son moderados **Y** ayudas son moderadas **Y** emoción es neutra, **ENTONCES** desempeño es medio.
- **SI** tiempo es lento **Y** errores son muchos **Y** ayudas son muchas **Y** emoción es neutra, **ENTONCES** desempeño es bajo.

Las reglas pueden tener grados de activación parciales. La inferencia agrega sus resultados y obtiene una puntuación numérica por defuzzificación (centroide, por defecto en `scikit-fuzzy.control`).

Para imprimir las reglas:

```python
evaluador = FuzzyLevelEvaluator()
print(evaluador.resumen_reglas())                                # tabla compacta
print(evaluador.describir_reglas())                              # las 81 reglas
print(evaluador.describir_reglas(solo_afectadas_por_emocion=True))  # solo las 13 que cambian
```

### Ejemplo de uso

```python
from tutoria.services.fuzzy_system.FuzzyLevelEvaluator import FuzzyLevelEvaluator

evaluador = FuzzyLevelEvaluator()

# Con la distribución de emociones del ejercicio
resultado = evaluador.evaluar(
    tiempo_minutos=7,
    errores=1,
    ayudas=3,
    emocion={"neutral": 0.6, "happy": 0.4},
)
print(resultado)

# Sin datos de emoción (cámara apagada): se asume neutra
print(evaluador.evaluar(tiempo_minutos=7, errores=1, ayudas=3))
```

El parámetro `emocion` acepta `None`, el nombre de una emoción (`"happy"`) o un diccionario de proporciones. El resultado es un diccionario:

| Clave | Contenido |
|---|---|
| `puntuacion` | Desempeño de 0 a 100 |
| `decision` | Decisión preliminar individual (`subir`, `mantener` o `bajar`) |
| `valor_emocional` | Valor emocional de 0 a 10 que entró al sistema |
| `categoria_emocion` | `negativa`, `neutra` o `positiva` |
| `emocion_dominante` | Emoción que más tiempo estuvo presente (o `None`) |

La puntuación depende de las funciones de pertenencia y las reglas que se encuentren configuradas. **La decisión real de cambio de nivel se calcula en `LevelProgressionManager`, no con la decisión preliminar individual de `FuzzyLevelEvaluator`.**

## Progresión de niveles

TutorIA reúne las puntuaciones de **dos ejercicios resueltos correctamente** y utiliza su promedio para decidir el siguiente nivel. Como la emoción ya forma parte de cada puntuación, influye en la decisión a través del promedio.

\[
\text{Promedio} = \frac{P_1 + P_2}{2}
\]

Donde `P1` y `P2` representan las puntuaciones difusas obtenidas en cada ejercicio.

### Umbrales de progresión

| Nivel actual | Bajar | Mantener | Subir |
|---|---|---|---|
| **Básico** | No aplica | Promedio menor que 65 | Promedio de 65 o más |
| **Intermedio** | Promedio menor que 60 | De 60 a menos de 75 | Promedio de 75 o más |
| **Avanzado** | Promedio menor que 70 | Promedio de 70 o más | No aplica |

Estos umbrales corresponden a la política actual del proyecto; no son escalas pedagógicas validadas externamente.

### Reglas de la etapa

- La evaluación difusa se calcula al completar **cada** ejercicio correctamente.
- **Primer ejercicio correcto:** se muestra la puntuación, pero **no** se revela si el alumno sube o baja.
- **Segundo ejercicio correcto:** se calcula el promedio de ambas puntuaciones, se anuncia la decisión y se aplica el cambio de nivel si corresponde.
- Si el alumno permanece en el mismo nivel, comienza una nueva etapa de dos ejercicios.
- Si cambia de nivel, se actualizan las instrucciones del tutor, se genera un nuevo problema y se reinicia el contexto de Ayuda.
- En básico no se desciende por debajo del nivel mínimo; en avanzado no existe un nivel superior.

### Ejemplo

Un alumno de **intermedio** obtiene **37.59** y **69.93** puntos:

```text
Ejercicio 1: 37.59
Ejercicio 2: 69.93
Promedio:    53.76
Nivel actual: Intermedio
Decisión: Bajar a Básico
```

El descenso corresponde a la regla actual para intermedio: promedio inferior a 60.

### Implementación del gestor

La clase `LevelProgressionManager` expone el método:

```python
registrar_resultado(puntuacion: float, emocion: str | None = None) -> dict
```

Este método almacena las puntuaciones, devuelve un estado parcial tras el primer ejercicio y realiza la decisión definitiva al completar el segundo. El parámetro opcional `emocion` (la emoción dominante del ejercicio) no altera la decisión, porque la emoción ya está incorporada en la puntuación; solo se conserva en la clave `emociones` del resultado para poder mostrarla.

## Componentes principales

| Componente | Responsabilidad |
|---|---|
| `MainWindow` | Coordinación de interfaz, eventos y ciclo de ejercicio |
| `CodeEditor` | Edición del código Python |
| `DigitalChronometer` | Medición del tiempo por ejercicio |
| `CustomCounter` | Conteo de errores |
| `ChatBotChat` | Interfaz de conversación y burbujas de mensajes |
| `CameraWidget` | Vista de la cámara con el recuadro del rostro y la emoción actual; gestiona el aviso de privacidad y el botón de apagado |
| `MonitorEmocion` | Captura, detección de rostro y clasificación de emociones en un hilo aparte; acumula la distribución por ejercicio |
| `StreamWorker` | Recepción en streaming de las respuestas del agente |
| `TutorPrompt` | Restricciones, temas y comportamiento del tutor por nivel |
| `TutorAgent` | Llamadas al modelo, generación, ayuda y revisión estructurada |
| `ReviewWorker` | Revisión asíncrona respecto al hilo principal de Qt |
| `ReviewCode` | Contrato Pydantic del resultado de la revisión |
| `ResultDialog` | Veredicto Markdown, estadísticas, emoción predominante y resultados del nivel |
| `FuzzyLevelEvaluator` | Sistema difuso Mamdani de cuatro entradas |
| `LevelProgressionManager` | Política de niveles y evaluación por dos ejercicios |

### Reinicio del chat de Ayuda

Al presentar un nuevo ejercicio, el chat visible se limpia y se restablece el mensaje:

> ¡Hola! Soy tu tutor. Pídeme ayuda cuando la necesites.

El método `ChatBotChat.clear_messages()` conserva el elemento `stretch` del layout; `clear_chat()` puede reutilizar ese método y después llamar a `add_bot_message()`. También se restablecen el contador de ayudas y el identificador del hilo conversacional para evitar que las ayudas de un problema anterior se mezclen con las del nuevo.

## Pruebas y validación

### Prueba del evaluador difuso

Si el módulo de pruebas está instalado en `src/tutoria/services/fuzzy_system/test.py`:

```bash
uv run python src/tutoria/services/fuzzy_system/test.py
```

Para ver las reglas (tabla resumen y las que modifica la emoción):

```bash
uv run python src/tutoria/services/fuzzy_system/FuzzyLevelEvaluator.py
```

### Prueba del reconocimiento de emociones

Con el modelo ya descargado, este comando abre la cámara durante unos 20 segundos y muestra la emoción detectada:

```bash
uv run python src/tutoria/services/emotion_reconocer/emociones_tutor.py
```

### Prueba de progresión

```python
from tutoria.services.fuzzy_system.LevelProgressionManager import LevelProgressionManager

manager = LevelProgressionManager()

print(manager.registrar_resultado(85.0))
print(manager.registrar_resultado(90.0))
# Tras el segundo resultado, debe avanzar de básico a intermedio.

print(manager.registrar_resultado(45.0))
print(manager.registrar_resultado(40.0))
# En intermedio, el promedio 42.5 provoca descenso a básico.
```

## Privacidad y seguridad

### Cámara y datos faciales

- **Procesamiento local:** el análisis se realiza en el equipo del alumno. No se envía ninguna imagen ni video a servicios externos.
- **No se almacenan imágenes ni video:** el módulo solo conserva en memoria las etiquetas de emoción y sus conteos, que se reinician en cada ejercicio.
- **Consentimiento:** la primera vez se muestra un aviso breve que debe aceptarse para activar la cámara; la preferencia se recuerda mediante `QSettings`.
- **Control del alumno:** la cámara puede apagarse y volver a encenderse en cualquier momento, y la aplicación funciona igual sin ella.
- **Uso en instituciones:** si se utiliza con estudiantes reales, conviene obtener su consentimiento informado (y el de sus tutores en el caso de menores) y revisar la normativa de protección de datos personales aplicable.
Proyecto académico desarrollado por **Chris6264**.

**Licencia:** por definir.
