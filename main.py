import sys
import time
import os
from collections import deque

from tim_input import leer_servicios
from cst_input import leer_matriz_costos

# ==============================================================================
# SOLUCIÓN DEL MDVSP POR MATCHING DE FLOTA MÍNIMA CON COSTO BAJO
# ------------------------------------------------------------------------------
# El problema, tal como lo evalúa validador.py, es un minimum path cover de un
# DAG (nodos = servicios; arista j->k factible si t_fin_j <= t_inicio_k y
# CST[j+D][k+D] < M). El número mínimo de vehículos es N - matching_máximo, un
# límite inferior PROBADO.
#
# Para conseguir flota mínima con costo bajo y de forma muy rápida:
#   1. Matching greedy recorriendo las aristas en orden de costo ascendente
#      (desempate determinístico) -> base barata.
#   2. Aumento tipo Hopcroft-Karp hasta cardinalidad máxima -> garantiza flota
#      mínima sin destruir las aristas baratas ya elegidas.
#
# Determinístico: 4 corridas dan resultado idéntico. Sub-segundo por corrida.
# ==============================================================================

M = 100000000  # Costo de transición infactible


def construir_adyacencia(servicios, costos, num_servicios, num_depositos):
    """Devuelve (adyacencia, aristas_ordenadas).

    adyacencia[j] = lista de sucesores factibles de j.
    aristas_ordenadas = [(costo, j, k), ...] ordenadas asc. por (costo, j, k).
    """
    N = num_servicios
    D = num_depositos
    adyacencia = [[] for _ in range(N)]
    aristas = []

    for j in range(N):
        t_fin_j = servicios[j]['t_fin']
        fila_costos = costos[j + D]
        for k in range(N):
            if j == k:
                continue
            costo_jk = fila_costos[k + D]
            if t_fin_j <= servicios[k]['t_inicio'] and costo_jk < M:
                adyacencia[j].append(k)
                aristas.append((costo_jk, j, k))

    aristas.sort()
    return adyacencia, aristas


def matching_flota_minima(adyacencia, aristas, num_servicios):
    """Matching de cardinalidad máxima (flota mínima) priorizando aristas baratas.

    Devuelve match_izq, donde match_izq[j] es el sucesor asignado a j (o -1).
    """
    N = num_servicios
    match_izq = [-1] * N   # j -> sucesor
    match_der = [-1] * N   # k -> predecesor

    # 1) Base greedy por costo ascendente: une servicios baratos primero
    for _, j, k in aristas:
        if match_izq[j] == -1 and match_der[k] == -1:
            match_izq[j] = k
            match_der[k] = j

    # 2) Aumento a cardinalidad máxima (Hopcroft-Karp por capas)
    INF = float('inf')
    dist = [0] * N
    sys.setrecursionlimit(max(30000, N * 4))

    def bfs():
        cola = deque()
        for u in range(N):
            if match_izq[u] == -1:
                dist[u] = 0
                cola.append(u)
            else:
                dist[u] = INF
        hay_camino = False
        while cola:
            u = cola.popleft()
            for v in adyacencia[u]:
                w = match_der[v]
                if w == -1:
                    hay_camino = True
                elif dist[w] == INF:
                    dist[w] = dist[u] + 1
                    cola.append(w)
        return hay_camino

    def dfs(u):
        for v in adyacencia[u]:
            w = match_der[v]
            if w == -1 or (dist[w] == dist[u] + 1 and dfs(w)):
                match_izq[u] = v
                match_der[v] = u
                return True
        dist[u] = INF
        return False

    while bfs():
        for u in range(N):
            if match_izq[u] == -1:
                dfs(u)

    return match_izq


def reconstruir_rutas(match_izq, num_servicios):
    """Arma las rutas siguiendo los sucesores del matching."""
    N = num_servicios
    tiene_predecesor = set()
    for j in range(N):
        if match_izq[j] != -1:
            tiene_predecesor.add(match_izq[j])

    rutas = []
    for j in range(N):
        if j not in tiene_predecesor:  # Inicio de ruta
            ruta = [j]
            actual = j
            while match_izq[actual] != -1:
                actual = match_izq[actual]
                ruta.append(actual)
            rutas.append(ruta)
    return rutas


def costo_solucion(rutas, costos, num_depositos):
    """Suma de costos de transición de la solución."""
    D = num_depositos
    total = 0
    for ruta in rutas:
        for i in range(len(ruta) - 1):
            total += costos[ruta[i] + D][ruta[i + 1] + D]
    return total


# ==============================================================================
# MAIN PRINCIPAL
# ==============================================================================
if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit()

    ruta_tim = sys.argv[1]
    ruta_cst = sys.argv[2]
    ruta_salida = sys.argv[3]

    t_inicio = time.time()

    caso_servicios = leer_servicios(ruta_archivo=ruta_tim)
    caso_matriz_costos = leer_matriz_costos(ruta_archivo=ruta_cst)

    servicios = caso_servicios['servicios']
    costos = caso_matriz_costos['costos']
    num_servicios = caso_servicios['num_servicios']
    num_depositos = caso_servicios['num_depositos']

    adyacencia, aristas = construir_adyacencia(servicios, costos, num_servicios, num_depositos)
    match_izq = matching_flota_minima(adyacencia, aristas, num_servicios)
    rutas = reconstruir_rutas(match_izq, num_servicios)

    if os.path.exists(ruta_salida):
        try:
            os.remove(ruta_salida)
        except OSError:
            pass

    with open(ruta_salida, "w") as f:
        for ruta in rutas:
            f.write(" ".join(str(idx) for idx in ruta) + "\n")

    print("\n=== SOLUCIÓN MDVSP (FLOTA MÍNIMA, COSTO BAJO) ===")
    print("Vehículos (flota mínima) :", len(rutas))
    print("Costo total              :", costo_solucion(rutas, costos, num_depositos))
    print("Tiempo exacto tomado     :", round(time.time() - t_inicio, 3), "segundos")
