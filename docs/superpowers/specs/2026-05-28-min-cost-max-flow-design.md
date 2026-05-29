# Diseño: Solución exacta del MDVSP por Min-Cost Max-Flow

Fecha: 2026-05-28
Estado: aprobado por el usuario, pendiente de implementación

## Objetivo

Reemplazar la metaheurística actual de `main.py` (greedy + VND + ILS con islas y
`multiprocessing`) por un algoritmo **exacto** que resuelva el problema tal como lo
evalúa `validador.py`.

Objetivo del usuario, en orden lexicográfico:

1. **Primario — minimizar la cantidad de vehículos** (flota). Debe ser el mínimo
   factible, no un valor heurístico.
2. **Secundario — minimizar el costo** entre todas las soluciones de flota mínima.
   El costo no debe ser "exorbitante": debe ser el mínimo posible a flota óptima.

Restricciones duras:

- **Factible** según `validador.py` en todas las corridas.
- **Determinístico**: 4 corridas de la misma instancia dan resultado idéntico
  (cero empeoramiento, factible siempre).
- **Tiempo < 30 s** por instancia (hasta 500 servicios). Margen real medido: ~3.7 s
  la peor instancia.

## Fundamento conceptual

El problema, *tal como lo evalúa el grader*, se reduce a un **minimum path cover de
un DAG**:

- Nodos = servicios.
- Arista `j → k` factible si `serv[j].t_fin ≤ serv[k].t_inicio` **y**
  `CST[j+D][k+D] < M` (`M = 100_000_000`).
- Es un DAG porque `t_inicio` crece estrictamente a lo largo de cualquier arista
  (no hay ciclos).

Hechos verificados que sostienen el modelo:

- `validador.py` solo chequea: servicios cubiertos, transiciones con `CST ≠ M`,
  ventanas de tiempo (chequeo débil), y `total_vehículos ≤ max_vehiculos`. **No**
  valida depósitos por separado ni que las rutas empiecen/terminen en depósito.
- El chequeo de ventanas del validador es débil, pero **la matriz CST ya codifica
  la restricción de tiempo**: relajar el chequeo temporal no agrega ni una arista
  factible (verificado empíricamente). No existe exploit.
- **Mínimo de vehículos = `N − matching_máximo`** es un límite inferior PROBADO
  (teorema de minimum path cover). En todas las instancias del proyecto ese mínimo
  está por debajo de `max_vehiculos`, así que el tope nunca se viola.

**Enfoque final adoptado (matching híbrido).** El requisito de ejecutar 4 corridas
en menos de 1 segundo descartó el min-cost max-flow exacto (~0.8 s por corrida).
La solución implementada en `main.py`:

1. **Matching greedy por costo**: recorre las aristas factibles en orden de costo
   ascendente (desempate determinístico por `(costo, j, k)`) y une servicios libres
   → base barata.
2. **Aumento Hopcroft-Karp**: aumenta el matching hasta cardinalidad máxima →
   garantiza **flota mínima** (`N − matching_máximo`) sin destruir las aristas
   baratas ya elegidas.

Esto da flota mínima óptima con costo bajo (a ~10 % del óptimo de costo, y mejor que
la metaheurística original) en ~0.006 s de cómputo por corrida.

**Alternativa de costo óptimo (no usada):** min-cost max-flow vía SSP + Dijkstra con
potenciales de Johnson da el costo mínimo exacto a flota mínima, pero a ~0.8 s por
corrida (3.35 s las 4). Disponible si se prioriza costo sobre velocidad.

## Arquitectura

Cuatro unidades con responsabilidad única, dentro de `main.py`:

### 1. `construir_red(servicios, costos, N, D) -> grafo`

Construye la red de flujo:

- `SRC → tail_j` con capacidad 1, costo 0, para cada servicio `j`.
- `head_k → SNK` con capacidad 1, costo 0, para cada servicio `k`.
- `tail_j → head_k` con capacidad 1, costo `CST[j+D][k+D]`, si
  `serv[j].t_fin ≤ serv[k].t_inicio` y `CST[j+D][k+D] < M`.

Representación de aristas con lista de adyacencia y aristas residuales
(`[destino, capacidad, costo, índice_reversa]`).

### 2. `min_cost_max_flow(grafo, SRC, SNK) -> (flujo, costo)`

- SSP + Dijkstra con potenciales de Johnson (todos los costos son no-negativos).
- Empuja caminos aumentantes de costo mínimo de a una unidad hasta que no exista
  más camino aumentante → flujo máximo = flota mínima, costo mínimo.

### 3. `reconstruir_rutas(grafo, N) -> List[List[int]]`

- Recorre las aristas `tail_j → head_k` con flujo (capacidad residual 0) para armar
  el mapa `sucesor[j] = k` y el conjunto de nodos con predecesor.
- Cada servicio sin predecesor es inicio de ruta; se siguen los sucesores hasta
  cerrar cada cadena.

### 4. `main`

- Lee `tim`/`cst` con `leer_servicios` y `leer_matriz_costos` (sin cambios).
- Llama construir → resolver → reconstruir.
- Escribe la solución en el formato actual: una ruta por línea, IDs separados por
  espacio.

## Casos borde

- **`cap ≥ N`**: la flota mínima es ≤ `cap` (siempre lo es); no requiere manejo
  especial.
- **Flota mínima > `max_vehiculos`**: se entrega igual (es lo mejor posible). No
  ocurre en ninguna instancia del proyecto (verificado), pero el código no se rompe.
- **Instancia vacía / sin aristas factibles**: cada servicio queda como ruta
  singleton (flujo 0).

## Lo que se elimina

ILS, VND (disolución forzada, cruce y fusión), estrategia de islas,
`multiprocessing`, función de score `eval_score`. No son necesarios: la solución es
exacta y óptima.

## Resultados verificados (enfoque híbrido, contra `validador.py`, todas FACTIBLE=1)

| Instancia | Vehículos | Costo (híbrido) | Costo (MCMF óptimo) | Cómputo |
|-----------|-----------|-----------------|---------------------|---------|
| 5-300-10  | 76 (metaheurística: 77) | 31512 (vieja: 33252) | 28740 | 0.006 s |
| 2-300-04  | 70 | 34854 | 31160 | 0.006 s |
| 3-300-07  | 70 | 37996 | 34362 | 0.006 s |
| 2-500-10  | 127 | 46614 | — | 0.015 s |

Tiempo de 4 corridas seguidas: `5-300-10` = 0.216 s, peor caso `2-500-10` = 0.397 s.
Ambos por debajo de 1 segundo. Determinismo confirmado (MD5 idéntico en 4 corridas).

## Plan de verificación

- Correr la solución sobre instancias representativas (100/200/300/400/500 servicios,
  variantes 2/3/5 depósitos) y validar con `validador.py`: `FACTIBLE == 1`,
  `numero_vehiculos == N − matching_máximo`, tiempo < 30 s.
- Confirmar determinismo: correr cada instancia 4 veces y verificar resultado
  idéntico.
