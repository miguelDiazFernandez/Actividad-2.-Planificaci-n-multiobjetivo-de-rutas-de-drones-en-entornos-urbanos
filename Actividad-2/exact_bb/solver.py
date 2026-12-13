import time


def resolver_bb(evaluar_ruta, destinos, max_segundos=1.5):
  
    inicio = time.perf_counter()
    n = len(destinos)
    usados = [False] * n
    mejor_escalar = float("inf")
    soluciones = []

    def backtrack(orden_actual, dist_acum):
        nonlocal mejor_escalar

        if time.perf_counter() - inicio > max_segundos:
            return

        # Poda: si ya llevamos más distancia que el mejor coste escalar, cortamos
        if dist_acum > mejor_escalar and mejor_escalar < float("inf"):
            return

        if len(orden_actual) == n:
            res = evaluar_ruta(orden_actual)
            escalar = res["distancia"] + res["riesgo"] * 10 + res["recargas"] * 20
            soluciones.append(res)
            if escalar < mejor_escalar:
                mejor_escalar = escalar
            return

        ultimo = destinos[orden_actual[-1]] if orden_actual else (0.0, 0.0)
        for i in range(n):
            if not usados[i]:
                dx = destinos[i][0] - ultimo[0]
                dy = destinos[i][1] - ultimo[1]
                paso = (dx * dx + dy * dy) ** 0.5
                usados[i] = True
                orden_actual.append(i)
                backtrack(orden_actual, dist_acum + paso)
                orden_actual.pop()
                usados[i] = False

    backtrack([], 0.0)
    if not soluciones:
        soluciones.append(evaluar_ruta(list(range(n))))
    return soluciones