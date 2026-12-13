import math


def resolver_geo(evaluar_ruta, destinos, poligonos, cruza_poligono):
  
    n = len(destinos)
    no_visitados = set(range(n))
    actual = (0.0, 0.0)
    orden = []

    while no_visitados:
        candidatos_limpios = []
        todos_candidatos = []

        for idx in no_visitados:
            p = destinos[idx]
            d = math.dist(actual, p)
            cruza = any(cruza_poligono(actual, p, poly) for poly in poligonos)
            todos_candidatos.append((d, idx))
            if not cruza:
                candidatos_limpios.append((d, idx))

        if candidatos_limpios:
            _, elegido = min(candidatos_limpios, key=lambda x: x[0])
        else:
            _, elegido = min(todos_candidatos, key=lambda x: x[0])

        orden.append(elegido)
        no_visitados.remove(elegido)
        actual = destinos[elegido]

    return [evaluar_ruta(orden)]