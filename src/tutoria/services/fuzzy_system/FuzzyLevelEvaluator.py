from collections.abc import Mapping
from itertools import product

import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

VALOR_EMOCIONAL = {
    "happy": 9.0,
    "surprise": 7.0,   
    "neutral": 5.0,
    "sad": 2.5,
    "fear": 2.0,
    "angry": 1.5,
    "disgust": 1.5,
}
VALOR_EMOCIONAL_NEUTRA = 5.0  

PENALIZACION_NEGATIVA = 1  
UMBRAL_PENALIZACION = 5    
BONUS_POSITIVO = 1        
UMBRAL_BONUS = 4            


class FuzzyLevelEvaluator:
    def __init__(self):
        self.tiempo = ctrl.Antecedent(np.arange(0, 30.1, 0.1), "tiempo")
        self.errores = ctrl.Antecedent(np.arange(0, 10.1, 0.1), "errores")
        self.ayudas = ctrl.Antecedent(np.arange(0, 10.1, 0.1), "ayudas")
        self.emocion = ctrl.Antecedent(np.arange(0, 10.1, 0.1), "emocion")
        self.desempeno = ctrl.Consequent(np.arange(0, 101, 1), "desempeno")

        self.tiempo["rapido"] = fuzz.trapmf(self.tiempo.universe, [0, 0, 3, 7])
        self.tiempo["normal"] = fuzz.trimf(self.tiempo.universe, [4, 9, 15])
        self.tiempo["lento"] = fuzz.trapmf(self.tiempo.universe, [12, 16, 30, 30])

        self.errores["pocos"] = fuzz.trapmf(self.errores.universe, [0, 0, 1, 3])
        self.errores["moderados"] = fuzz.trimf(self.errores.universe, [1, 4, 7])
        self.errores["muchos"] = fuzz.trapmf(self.errores.universe, [5, 8, 10, 10])

        self.ayudas["pocas"] = fuzz.trapmf(self.ayudas.universe, [0, 0, 1, 3])
        self.ayudas["moderadas"] = fuzz.trimf(self.ayudas.universe, [1, 4, 7])
        self.ayudas["muchas"] = fuzz.trapmf(self.ayudas.universe, [5, 8, 10, 10])

        self.emocion["negativa"] = fuzz.trapmf(self.emocion.universe, [0, 0, 2, 4.5])
        self.emocion["neutra"] = fuzz.trimf(self.emocion.universe, [3.5, 5, 6.5])
        self.emocion["positiva"] = fuzz.trapmf(self.emocion.universe, [5.5, 8, 10, 10])

        self.desempeno["bajo"] = fuzz.trimf(self.desempeno.universe, [0, 0, 40])
        self.desempeno["medio"] = fuzz.trimf(self.desempeno.universe, [30, 50, 70])
        self.desempeno["alto"] = fuzz.trimf(self.desempeno.universe, [60, 100, 100])

        self.sistema = ctrl.ControlSystem(self._crear_reglas())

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

    @staticmethod
    def calcular_valor_emocion(emocion) -> float:
        if not emocion:
            return VALOR_EMOCIONAL_NEUTRA

        if isinstance(emocion, str):
            clave = emocion.lower()
            if clave not in VALOR_EMOCIONAL:
                raise ValueError(f"Emoción no reconocida: {emocion!r}")
            return VALOR_EMOCIONAL[clave]

        if isinstance(emocion, Mapping):
            total = sum(emocion.values())
            if total <= 0:
                return VALOR_EMOCIONAL_NEUTRA
            suma = 0.0
            for clase, peso in emocion.items():
                clave = clase.lower()
                if clave not in VALOR_EMOCIONAL:
                    raise ValueError(f"Emoción no reconocida: {clase!r}")
                suma += VALOR_EMOCIONAL[clave] * peso
            return suma / total

        raise TypeError("La emoción debe ser None, un str o un dict de proporciones.")

    @staticmethod
    def _dominante(emocion):
        if isinstance(emocion, str):
            return emocion.lower()
        if isinstance(emocion, Mapping) and emocion:
            return max(emocion, key=emocion.get).lower()
        return None

    def evaluar(
        self,
        tiempo_minutos: float,
        errores: int,
        ayudas: int,
        emocion=None,
    ) -> dict:
        if tiempo_minutos < 0 or errores < 0 or ayudas < 0:
            raise ValueError("Las entradas no pueden ser negativas.")

        valor_emocion = min(max(self.calcular_valor_emocion(emocion), 0.0), 10.0)

        simulacion = ctrl.ControlSystemSimulation(self.sistema)
        simulacion.input["tiempo"] = min(tiempo_minutos, 30)
        simulacion.input["errores"] = min(errores, 10)
        simulacion.input["ayudas"] = min(ayudas, 10)
        simulacion.input["emocion"] = valor_emocion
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
                self.emocion.universe, self.emocion[nombre].mf, valor_emocion))
            for nombre in ("negativa", "neutra", "positiva")
        }

        return {
            "puntuacion": round(puntuacion, 2),
            "decision": decision,
            "valor_emocional": round(valor_emocion, 2),
            "categoria_emocion": max(pertenencias, key=pertenencias.get),
            "emocion_dominante": self._dominante(emocion),
        }