import math
import random


def resolver_sa(evaluar_ruta, orden_inicial, iteraciones=400, temp_inicial=50.0, enfriamiento=0.985, semilla=0):
  
    rng = random.Random(semilla)
    actual_orden = list(orden_inicial)
    actual_eval = evaluar_ruta(actual_orden)

    def coste(ev):
        return ev["distancia"] + ev["riesgo"] * 10 + ev["recargas"] * 20

    actual_coste = coste(actual_eval)
    temp = temp_inicial
    exploradas = [actual_eval]

    n = len(actual_orden)
    if n < 2:
        return exploradas

    for _ in range(iteraciones):
        i, j = rng.sample(range(n), 2)
        vecino_orden = list(actual_orden)
        vecino_orden[i], vecino_orden[j] = vecino_orden[j], vecino_orden[i]

        vecino_eval = evaluar_ruta(vecino_orden)
        vecino_coste = coste(vecino_eval)
        exploradas.append(vecino_eval)

        delta = vecino_coste - actual_coste
        if delta <= 0 or (temp > 1e-6 and rng.random() < math.exp(-delta / temp)):
            actual_orden = vecino_orden
            actual_eval = vecino_eval
            actual_coste = vecino_coste

        temp *= enfriamiento

    return exploradas