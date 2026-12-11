"""Widget de Qt (PySide6): muestra la cámara en vivo y la emoción detectada.

Colócalo en: src/tutoria/gui/components/CameraWidget.py
Uso:
    self.camera = CameraWidget()
    layout.addWidget(self.camera)
"""
import cv2
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget)

from tutoria.services.emotion_reconocer.emociones_tutor import MonitorEmocion

TEXTO_CONSENTIMIENTO = (
    "Se usará tu cámara para estimar tu expresión mientras practicas. "
    "Todo se procesa en tu equipo, no se guarda video ni imágenes y puedes "
    "apagarla cuando quieras.\n\n¿Activarla?"
)


class CameraWidget(QWidget):
    def __init__(self, monitor=None, parent=None, fps=15, mostrar_emocion=True,
                 autostart=True, permitir_apagar=True):
        """autostart: enciende la cámara sola al mostrarse la ventana.
        permitir_apagar: muestra el botón para apagarla (recomendado por privacidad)."""
        super().__init__(parent)
        self.monitor = monitor or MonitorEmocion()
        self._activa = False
        self._autostart = autostart
        self._arranque_hecho = False
        self._permitir_apagar = permitir_apagar
        self._cfg = QSettings("TutorIA", "TutorIA")
        # El aviso de privacidad se acepta una sola vez y se recuerda
        self._consentido = self._cfg.value("camara/consentido", False, type=bool)
        self._mostrar_emocion = mostrar_emocion

        self.video = QLabel("Cámara apagada")
        self.video.setFixedSize(320, 240)
        self.video.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video.setWordWrap(True)
        self.video.setStyleSheet(
            "background:#1e1e1e; color:#aaaaaa; border-radius:8px; padding:6px;")

        self.lbl_emocion = QLabel("")
        self.lbl_emocion.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn = QPushButton("Activar cámara")
        self.btn.clicked.connect(self.alternar)
        self.btn.setVisible(permitir_apagar)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.video)
        if mostrar_emocion:
            layout.addWidget(self.lbl_emocion)
        layout.addWidget(self.btn)

        self.timer = QTimer(self)
        self.timer.setInterval(int(1000 / fps))
        self.timer.timeout.connect(self._actualizar)

    # ---------- arranque automático ----------
    def showEvent(self, event):
        super().showEvent(event)
        if self._autostart and not self._arranque_hecho:
            self._arranque_hecho = True
            QTimer.singleShot(300, self.iniciar)   # tras mostrarse la ventana

    # ---------- control ----------
    def alternar(self):
        self.detener() if self._activa else self.iniciar()

    def iniciar(self):
        if not self._consentido:
            r = QMessageBox.question(self, "Cámara y emociones", TEXTO_CONSENTIMIENTO)
            if r != QMessageBox.StandardButton.Yes:
                self.video.setText("Cámara desactivada")
                self.btn.setVisible(True)          # permite activarla después
                return
            self._consentido = True
            self._cfg.setValue("camara/consentido", True)
        self.monitor.start(esperar=False)      # carga el modelo en segundo plano (no congela la UI)
        self._activa = True
        self.video.setText("Cargando cámara y modelo...")
        self.btn.setText("Apagar cámara")
        self.timer.start()

    def detener(self):
        self.timer.stop()
        self.monitor.stop()
        self._activa = False
        self.video.clear()
        self.video.setText("Cámara apagada")
        self.lbl_emocion.setText("")
        self.btn.setText("Activar cámara")

    # ---------- refresco ----------
    def _actualizar(self):
        if self.monitor.error:
            msg = self.monitor.error
            print("[CameraWidget] Error:", msg)
            self.detener()
            self.video.setText(f"⚠ {msg}")
            self.btn.setVisible(True)              # permite reintentar
            return
        if not self.monitor.listo:
            return
        datos = self.monitor.frame_actual()
        if datos is None:
            return

        rgb, rostro = datos
        if rostro:
            x, y, w, h = rostro
            cv2.rectangle(rgb, (x, y), (x + w, y + h), (0, 255, 0), 2)

        alto, ancho = rgb.shape[:2]
        img = QImage(rgb.data, ancho, alto, 3 * ancho, QImage.Format.Format_RGB888).copy()
        self.video.setPixmap(QPixmap.fromImage(img).scaled(
            self.video.size(), Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))

        if self._mostrar_emocion:
            e = self.monitor.ultimo()
            self.lbl_emocion.setText(
                f"{e['emocion']} ({e['confianza'] * 100:.0f}%)" if e else "Sin rostro detectado")

    def closeEvent(self, event):
        self.detener()
        super().closeEvent(event)