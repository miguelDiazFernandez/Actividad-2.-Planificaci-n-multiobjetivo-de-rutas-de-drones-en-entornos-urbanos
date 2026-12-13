import argparse
import json
import math
import os
import random
import time
import tracemalloc

import matplotlib.pyplot as plt

from exact_bb.solver import resolver_bb
from geo_heuristic.solver import resolver_geo
from metaheuristic.solver import resolver_sa


# --- 1. Geometría: intersección de segmentos (Tema 7) ---
def _orientacion(p, q, r):
    val = (q[1] - p[1]) * (r[0] - q[0]) - (q[0] - p[0]) * (r[1] - q[1])
    if abs(val) < 1e-9:
        return 0
    return 1 if val > 0 else 2


def _en_segmento(p, q, r):
    return (
        min(p[0], r[0]) - 1e-9 <= q[0] <= max(p[0], r[0]) + 1e-9
        and min(p[1], r[1]) - 1e-9 <= q[1] <= max(p[1], r[1]) + 1e-9
    )


def segmentos_intersectan(a, b, c, d):
    o1 = _orientacion(a, b, c)
    o2 = _orientacion(a, b, d)
    o3 = _orientacion(c, d, a)
    o4 = _orientacion(c, d, b)

    if o1 != o2 and o3 != o4:
        return True
    if o1 == 0 and _en_segmento(a, c, b):
        return True
    if o2 == 0 and _en_segmento(a, d, b):
        return True
    if o3 == 0 and _en_segmento(c, a, d):
        return True
    if o4 == 0 and _en_segmento(c, b, d):
        return True
    return False


def cruza_poligono(a, b, poligono):
    m = len(poligono)
    for i in range(m):
        c = tuple(poligono[i])
        d = tuple(poligono[(i + 1) % m])
        if segmentos_intersectan(a, b, c, d):
            return True
    return False


# --- 2. Generación y carga de instancias .json ---
def generar_instancia(n_destinos, n_poligonos=3, semilla=42):
    rng = random.Random(semilla + n_destinos)
    destinos = [[round(rng.uniform(5, 95), 2), round(rng.uniform(5, 95), 2)] for _ in range(n_destinos)]
    estaciones = [[30.0, 30.0], [70.0, 70.0]]

    poligonos = []
    for k in range(max(3, n_poligonos)):
        cx = rng.uniform(20, 80)
        cy = rng.uniform(20, 80)
        lado = rng.uniform(8, 14)
        poligonos.append([
            [round(cx, 2), round(cy, 2)],
            [round(cx + lado, 2), round(cy, 2)],
            [round(cx + lado, 2), round(cy + lado, 2)],
            [round(cx, 2), round(cy + lado, 2)],
        ])

    return {
        "n_destinos": n_destinos,
        "bateria_max": 90.0,
        "hub": [0.0, 0.0],
        "destinos": destinos,
        "estaciones": estaciones,
        "poligonos": poligonos,
    }


def guardar_y_cargar_instancias(ns=(10, 15, 20, 25)):
    os.makedirs("instancias", exist_ok=True)
    datos = {}
    for n in ns:
        ruta = os.path.join("instancias", f"inst_{n}.json")
        if not os.path.exists(ruta):
            inst = generar_instancia(n, n_poligonos=4, semilla=100)
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(inst, f, indent=2)
        with open(ruta, "r", encoding="utf-8") as f:
            datos[n] = json.load(f)
    return datos


# --- 3. Evaluación de ruta (distancia, riesgo, recargas) ---
def crear_evaluador(inst):
    hub = tuple(inst["hub"])
    destinos = [tuple(p) for p in inst["destinos"]]
    estaciones = [tuple(e) for e in inst["estaciones"]]
    poligonos = inst["poligonos"]
    bat_max = inst["bateria_max"]

    def evaluar(orden):
        puntos = [hub] + [destinos[i] for i in orden] + [hub]
        distancia = 0.0
        riesgo = 0.0
        recargas = 0
        bateria = bat_max

        for i in range(len(puntos) - 1):
            a, b = puntos[i], puntos[i + 1]
            d = math.dist(a, b)
            consumo = d * 1.4
            cruces = sum(1 for poly in poligonos if cruza_poligono(a, b, poly))

            if bateria < consumo:
                # Ir a la estación más cercana, recargar y seguir a b
                est = min(estaciones, key=lambda e: math.dist(a, e))
                d_est = math.dist(a, est)
                d_b = math.dist(est, b)
                cruces_est = sum(1 for poly in poligonos if cruza_poligono(a, est, poly))
                cruces_b = sum(1 for poly in poligonos if cruza_poligono(est, b, poly))

                distancia += d_est + d_b
                riesgo += (d_est + d_b) * 0.2 + (cruces_est + cruces_b) * 25.0
                recargas += 1
                bateria = max(0.0, bat_max - d_b * 1.4)
            else:
                distancia += d
                riesgo += d * 0.2 + cruces * 25.0
                bateria -= consumo

        return {
            "distancia": round(distancia, 3),
            "riesgo": round(riesgo, 3),
            "recargas": recargas,
        }

    return evaluar, destinos, poligonos


# --- 4. Frontera de Pareto, hipervolumen y diversidad ---
def domina(a, b):
    keys = ("distancia", "riesgo", "recargas")
    no_peor = all(a[k] <= b[k] for k in keys)
    estricto = any(a[k] < b[k] for k in keys)
    return no_peor and estricto


def frontera_pareto(soluciones):
    pareto = []
    for s in soluciones:
        if not any(domina(otro, s) for otro in soluciones if otro is not s):
            if s not in pareto:
                pareto.append(s)
    return pareto


def calcular_hipervolumen(pareto, ref=(500.0, 200.0, 15.0)):
    if not pareto:
        return 0.0
    total = 0.0
    for p in pareto:
        dx = max(0.0, ref[0] - p["distancia"])
        dy = max(0.0, ref[1] - p["riesgo"])
        dz = max(0.0, ref[2] - p["recargas"])
        total += dx * dy * dz
    return total


def calcular_diversidad(pareto):
    if len(pareto) < 2:
        return 0.0
    dists = []
    for i in range(len(pareto)):
        for j in range(i + 1, len(pareto)):
            a, b = pareto[i], pareto[j]
            d = math.dist(
                (a["distancia"], a["riesgo"], a["recargas"]),
                (b["distancia"], b["riesgo"], b["recargas"]),
            )
            dists.append(d)
    return sum(dists) / len(dists)


# --- 5. Ejecución de experimentos y gráficas ---
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replicas", type=int, default=5)
    args = parser.parse_args()

    ns = [10, 15, 20, 25]
    instancias = guardar_y_cargar_instancias(ns)
    algoritmos = ["exact_bb", "geo_heuristic", "metaheuristic"]

    resumen = {
        alg: {"n": ns, "tiempo": [], "memoria_kb": [], "hipervolumen": [], "diversidad": []}
        for alg in algoritmos
    }

    for n in ns:
        evaluar, destinos, poligonos = crear_evaluador(instancias[n])
        print(f"\n=== Instancia N={n} ===")

        for alg in algoritmos:
            tiempos = []
            memorias = []
            todas_sol = []

            for r in range(args.replicas):
                tracemalloc.start()
                t0 = time.perf_counter()

                if alg == "exact_bb":
                    sols = resolver_bb(evaluar, destinos, max_segundos=1.0)
                elif alg == "geo_heuristic":
                    sols = resolver_geo(evaluar, destinos, poligonos, cruza_poligono)
                else:
                    base = [i for i, _ in enumerate(destinos)]
                    sols = resolver_sa(evaluar, base, iteraciones=300, semilla=r)

                dt = max(1e-6, time.perf_counter() - t0)
                _, pico = tracemalloc.get_traced_memory()
                tracemalloc.stop()

                tiempos.append(dt)
                memorias.append(pico / 1024.0)
                todas_sol.extend(sols)

            pareto = frontera_pareto(todas_sol)
            hv = calcular_hipervolumen(pareto)
            div = calcular_diversidad(pareto)

            resumen[alg]["tiempo"].append(sum(tiempos) / len(tiempos))
            resumen[alg]["memoria_kb"].append(sum(memorias) / len(memorias))
            resumen[alg]["hipervolumen"].append(hv)
            resumen[alg]["diversidad"].append(div)

            print(
                f"  {alg:14s} | t_med={resumen[alg]['tiempo'][-1]:.4f}s | "
                f"mem={resumen[alg]['memoria_kb'][-1]:.1f}KB | "
                f"HV={hv:.1f} | div={div:.2f} | pareto={len(pareto)}"
            )

    os.makedirs("resultados", exist_ok=True)

    # Gráfica 1: Tiempo vs N (escala logarítmica)
    plt.figure()
    for alg in algoritmos:
        plt.plot(ns, resumen[alg]["tiempo"], marker="o", label=alg)
    plt.yscale("log")
    plt.xlabel("N destinos")
    plt.ylabel("Tiempo medio (s, log)")
    plt.title("Tiempo de ejecución vs N")
    plt.legend()
    plt.grid(True)
    plt.savefig("resultados/tiempo_vs_n.png", dpi=150)
    plt.close()

    # Gráfica 2: Hipervolumen
    plt.figure()
    for alg in algoritmos:
        plt.plot(ns, resumen[alg]["hipervolumen"], marker="s", label=alg)
    plt.xlabel("N destinos")
    plt.ylabel("Hipervolumen")
    plt.title("Hipervolumen dominado por algoritmo")
    plt.legend()
    plt.grid(True)
    plt.savefig("resultados/hipervolumen.png", dpi=150)
    plt.close()

    # Gráfica 3: Diversidad de la frontera
    plt.figure()
    for alg in algoritmos:
        plt.plot(ns, resumen[alg]["diversidad"], marker="^", label=alg)
    plt.xlabel("N destinos")
    plt.ylabel("Diversidad (distancia media)")
    plt.title("Diversidad de la frontera de Pareto")
    plt.legend()
    plt.grid(True)
    plt.savefig("resultados/diversidad.png", dpi=150)
    plt.close()

    print("\nGráficas guardadas en la carpeta 'resultados/'.")


if __name__ == "__main__":
    main()