import json
import threading
import time
from collections import Counter, deque
from pathlib import Path
import cv2
import numpy as np
import keras

TRADUCCION = {
    'angry': 'Enojo', 'disgust': 'Disgusto', 'fear': 'Miedo',
    'happy': 'Felicidad', 'neutral': 'Neutro', 'sad': 'Tristeza',
    'surprise': 'Sorpresa',
}

NEGATIVAS = {'angry', 'disgust', 'fear', 'sad'}

class MonitorEmocion:
    def __init__(self, modelo=None, clases=None,
                 camara=0, intervalo=0.5, suavizado=6, historial_s=300, ancho_preview=320):

        base = Path(__file__).resolve().parent
        self.modelo_path = str(modelo or base / 'modelo_emociones.keras')
        self.clases_path = str(clases or base / 'class_names.json')
        self.camara = camara
        self.intervalo = intervalo
        self.suavizado = suavizado
        self.historial_s = historial_s
        self.ancho_preview = ancho_preview

        self.error = None
        self._stop = threading.Event()
        self._listo = threading.Event()
        self._lock = threading.Lock()
        self._hilo = None
        self._ultimo = None
        self._historial = deque()     
        self._conteo = Counter()
        self._frame = None            
        self._rostro = None            
        self._escala = 1.0

    def start(self, esperar=True, timeout=60):
        """Inicia el análisis. Si esperar=True, bloquea hasta que el modelo y la cámara estén listos."""
        if self._hilo and self._hilo.is_alive():
            return True
        self._stop.clear()
        self._listo.clear()
        self.error = None
        self._hilo = threading.Thread(target=self._run, daemon=True)
        self._hilo.start()
        if esperar:
            self._listo.wait(timeout)
        return self.error is None

    def stop(self):
        self._stop.set()
        if self._hilo:
            self._hilo.join(timeout=3)
        with self._lock:
            self._frame = None
            self._rostro = None
            self._ultimo = None

    def ultimo(self):
        with self._lock:
            return self._ultimo

    def resumen(self):
        with self._lock:
            total = sum(self._conteo.values())
            return {TRADUCCION.get(c, c): n / total for c, n in self._conteo.items()} if total else {}

    def reiniciar_conteo(self):
        with self._lock:
            self._conteo.clear()
            self._historial.clear()

    @property
    def muestras(self):
        with self._lock:
            return sum(self._conteo.values())

    def distribucion(self):
      with self._lock:
            total = sum(self._conteo.values())
            return {c: n / total for c, n in self._conteo.items()} if total else {}

    def proporcion_negativa(self, ventana_s=30):
        limite = time.time() - ventana_s
        with self._lock:
            recientes = [c for t, c in self._historial if t >= limite]
        return sum(c in NEGATIVAS for c in recientes) / len(recientes) if recientes else 0.0

    @property
    def listo(self):
        return self._listo.is_set()

    def frame_actual(self):
        with self._lock:
            if self._frame is None:
                return None
            rostro = None
            if self._rostro is not None:
                rostro = tuple(int(v * self._escala) for v in self._rostro)
            return self._frame.copy(), rostro

    def _guardar_preview(self, frame):
        h, w = frame.shape[:2]
        e = self.ancho_preview / w
        chico = cv2.resize(frame, (self.ancho_preview, int(h * e)), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(chico, cv2.COLOR_BGR2RGB)
        with self._lock:
            self._frame = rgb
            self._escala = e

    def _run(self):
        cap = None
        try:
            with open(self.clases_path, encoding='utf-8') as f:
                clases = json.load(f)
            modelo = keras.models.load_model(self.modelo_path)
            img = modelo.input_shape[1]
            cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

            cap = cv2.VideoCapture(self.camara)
            if not cap.isOpened():
                self.error = "No se pudo abrir la cámara (revisa permisos)."
                return
            self._listo.set()

            buffer = deque(maxlen=self.suavizado)
            t_ultimo = 0.0
            while not self._stop.is_set():
                ok, frame = cap.read()
                if not ok:
                    time.sleep(0.05)
                    continue
                frame = cv2.flip(frame, 1)          
                ahora = time.time()
                self._guardar_preview(frame)       
                if ahora - t_ultimo < self.intervalo:
                    continue                       
                t_ultimo = ahora

                gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                rostros = cascade.detectMultiScale(gris, 1.1, 5, minSize=(60, 60))
                if len(rostros) == 0:
                    buffer.clear()
                    with self._lock:
                        self._ultimo = None
                        self._rostro = None
                    continue

                x, y, w, h = max(rostros, key=lambda r: r[2] * r[3])
                with self._lock:
                    self._rostro = (int(x), int(y), int(w), int(h))
                roi = cv2.resize(gris[y:y + h, x:x + w], (img, img), interpolation=cv2.INTER_AREA)
                roi = np.stack([roi] * 3, axis=-1).astype('float32')
                lote = np.stack([roi, roi[:, ::-1]])                 
                prob = modelo(lote, training=False).numpy().mean(axis=0)

                buffer.append(prob)
                prob_media = np.mean(buffer, axis=0)
                i = int(np.argmax(prob_media))
                clase = clases[i]

                with self._lock:
                    self._ultimo = {
                        'emocion': TRADUCCION.get(clase.lower(), clase),
                        'clase': clase,
                        'confianza': float(prob_media[i]),
                        'probs': {TRADUCCION.get(c.lower(), c): float(p) for c, p in zip(clases, prob_media)},
                        't': ahora,
                    }
                    self._conteo[clase] += 1
                    self._historial.append((ahora, clase))
                    while self._historial and self._historial[0][0] < ahora - self.historial_s:
                        self._historial.popleft()
        except Exception as e:     
            self.error = f"{type(e).__name__}: {e}"
        finally:
            if cap is not None:
                cap.release()
            self._listo.set()


if __name__ == '__main__':
    m = MonitorEmocion()
    if m.start():
        for _ in range(40):
            print(m.ultimo())
            time.sleep(0.5)
        print("Resumen:", m.resumen())
    else:
        print("Error:", m.error)
    m.stop()