from collections.abc import Mapping
from itertools import product

import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# ---------------------------------------------------------------------------
# Valencia emocional (0 = muy negativa ... 5 = neutra ... 10 = muy positiva)
# para cada clase del modelo de reconocimiento de emociones.
# ---------------------------------------------------------------------------
VALENCIA = {
    "happy": 9.0,
    "surprise": 7.0,    # positiva, pero más ambigua que "happy"
    "neutral": 5.0,
    "sad": 2.5,
    "fear": 2.0,
    "angry": 1.5,
    "disgust": 1.5,
}
VALENCIA_NEUTRA = 5.0   # se usa si no hay datos de emoción (cámara apagada / sin rostro)

# ---------------------------------------------------------------------------
# Peso de la emoción en las reglas. La emoción es una señal débil (el modelo
# acierta ~69 %), así que solo DESEMPATA en la frontera medio/alto:
#   - emoción positiva: empuja a "alto" un desempeño que estaba en el límite (base 4)
#   - emoción negativa: frena un "alto" justo (base 5) dejándolo en "medio"
# Nunca hunde por sí sola a un alumno a "bajo". Para un efecto más fuerte, baja
# UMBRAL_PENALIZACION (p. ej. a 3 o a 0).
# La "base" es la suma de puntos de tiempo + errores + ayudas (0 a 6).
# ---------------------------------------------------------------------------
PENALIZACION_NEGATIVA = 1   # puntos que resta una emoción negativa
UMBRAL_PENALIZACION = 5     # ...solo si la base es >= 5 (desempeño ya alto)
BONUS_POSITIVO = 1          # puntos que suma una emoción positiva
UMBRAL_BONUS = 4            # ...solo si la base es >= 4 (cerca de alto)


class FuzzyLevelEvaluator:
    """Evalúa el desempeño del alumno mediante lógica difusa Mamdani.

    Entradas: tiempo, errores, ayudas y emoción predominante durante el ejercicio.
    """

    def __init__(self):
        self.tiempo = ctrl.Antecedent(np.arange(0, 30.1, 0.1), "tiempo")
        self.errores = ctrl.Antecedent(np.arange(0, 10.1, 0.1), "errores")
        self.ayudas = ctrl.Antecedent(np.arange(0, 10.1, 0.1), "ayudas")
        self.emocion = ctrl.Antecedent(np.arange(0, 10.1, 0.1), "emocion")
        self.desempeno = ctrl.Consequent(np.arange(0, 101, 1), "desempeno")

        # --- Tiempo ---
        self.tiempo["rapido"] = fuzz.trapmf(self.tiempo.universe, [0, 0, 3, 7])
        self.tiempo["normal"] = fuzz.trimf(self.tiempo.universe, [4, 9, 15])
        self.tiempo["lento"] = fuzz.trapmf(self.tiempo.universe, [12, 16, 30, 30])

        # --- Errores ---
        self.errores["pocos"] = fuzz.trapmf(self.errores.universe, [0, 0, 1, 3])
        self.errores["moderados"] = fuzz.trimf(self.errores.universe, [1, 4, 7])
        self.errores["muchos"] = fuzz.trapmf(self.errores.universe, [5, 8, 10, 10])

        # --- Ayudas ---
        self.ayudas["pocas"] = fuzz.trapmf(self.ayudas.universe, [0, 0, 1, 3])
        self.ayudas["moderadas"] = fuzz.trimf(self.ayudas.universe, [1, 4, 7])
        self.ayudas["muchas"] = fuzz.trapmf(self.ayudas.universe, [5, 8, 10, 10])

        # --- Emoción (valencia 0-10) ---
        self.emocion["negativa"] = fuzz.trapmf(self.emocion.universe, [0, 0, 2, 4.5])
        self.emocion["neutra"] = fuzz.trimf(self.emocion.universe, [3.5, 5, 6.5])
        self.emocion["positiva"] = fuzz.trapmf(self.emocion.universe, [5.5, 8, 10, 10])

        # --- Desempeño (salida) ---
        self.desempeno["bajo"] = fuzz.trimf(self.desempeno.universe, [0, 0, 40])
        self.desempeno["medio"] = fuzz.trimf(self.desempeno.universe, [30, 50, 70])
        self.desempeno["alto"] = fuzz.trimf(self.desempeno.universe, [60, 100, 100])

        self.sistema = ctrl.ControlSystem(self._crear_reglas())

    # ------------------------------------------------------------------
    # Reglas: 3 x 3 x 3 x 3 = 81
    # ------------------------------------------------------------------
    def _crear_reglas(self):
        categorias = [
            ("rapido", "normal", "lento"),
            ("pocos", "moderados", "muchos"),
            ("pocas", "moderadas", "muchas"),
            ("negativa", "neutra", "positiva"),
        ]
        puntuaciones = {
            "rapido": 2, "normal": 1, "lento": 0,
            "pocos": 2, "moderados": 1, "muchos": 0,
            "pocas": 2, "moderadas": 1, "muchas": 0,
        }

        reglas = []
        for tiempo, errores, ayudas, emocion in product(*categorias):
            base = (
                puntuaciones[tiempo]
                + puntuaciones[errores]
                + puntuaciones[ayudas]
            )

            # La emoción ajusta el puntaje base
            if emocion == "negativa" and base >= UMBRAL_PENALIZACION:
                total = base - PENALIZACION_NEGATIVA
            elif emocion == "positiva" and base >= UMBRAL_BONUS:
                total = base + BONUS_POSITIVO
            else:
                total = base

            if total >= 5:
                salida = "alto"
            elif total >= 3:
                salida = "medio"
            else:
                salida = "bajo"

            reglas.append(ctrl.Rule(
                self.tiempo[tiempo]
                & self.errores[errores]
                & self.ayudas[ayudas]
                & self.emocion[emocion],
                self.desempeno[salida],
            ))
        return reglas

    # ------------------------------------------------------------------
    # Emoción -> valencia numérica
    # ------------------------------------------------------------------
    @staticmethod
    def calcular_valencia(emocion) -> float:
        """Convierte la emoción en una valencia 0-10.

        - None o {}      -> 5.0 (neutra; el sistema se comporta como antes)
        - "happy"         -> valencia de esa emoción (la dominante)
        - {"happy": .2, "neutral": .7, ...} -> promedio ponderado de la distribución
        """
        if not emocion:
            return VALENCIA_NEUTRA

        if isinstance(emocion, str):
            clave = emocion.lower()
            if clave not in VALENCIA:
                raise ValueError(f"Emoción no reconocida: {emocion!r}")
            return VALENCIA[clave]

        if isinstance(emocion, Mapping):
            total = sum(emocion.values())
            if total <= 0:
                return VALENCIA_NEUTRA
            suma = 0.0
            for clase, peso in emocion.items():
                clave = clase.lower()
                if clave not in VALENCIA:
                    raise ValueError(f"Emoción no reconocida: {clase!r}")
                suma += VALENCIA[clave] * peso
            return suma / total

        raise TypeError("La emoción debe ser None, un str o un dict de proporciones.")

    @staticmethod
    def _dominante(emocion):
        if isinstance(emocion, str):
            return emocion.lower()
        if isinstance(emocion, Mapping) and emocion:
            return max(emocion, key=emocion.get).lower()
        return None

    # ------------------------------------------------------------------
    def evaluar(
        self,
        tiempo_minutos: float,
        errores: int,
        ayudas: int,
        emocion=None,
    ) -> dict:
        if tiempo_minutos < 0 or errores < 0 or ayudas < 0:
            raise ValueError("Las entradas no pueden ser negativas.")

        valencia = min(max(self.calcular_valencia(emocion), 0.0), 10.0)

        simulacion = ctrl.ControlSystemSimulation(self.sistema)
        simulacion.input["tiempo"] = min(tiempo_minutos, 30)
        simulacion.input["errores"] = min(errores, 10)
        simulacion.input["ayudas"] = min(ayudas, 10)
        simulacion.input["emocion"] = valencia
        simulacion.compute()

        puntuacion = float(simulacion.output["desempeno"])

        if puntuacion >= 65:
            decision = "subir"
        elif puntuacion >= 35:
            decision = "mantener"
        else:
            decision = "bajar"

        pertenencias = {
            nombre: float(fuzz.interp_membership(
                self.emocion.universe, self.emocion[nombre].mf, valencia))
            for nombre in ("negativa", "neutra", "positiva")
        }

        return {
            "puntuacion": round(puntuacion, 2),
            "decision": decision,
            "valencia": round(valencia, 2),
            "categoria_emocion": max(pertenencias, key=pertenencias.get),
            "emocion_dominante": self._dominante(emocion),
        }