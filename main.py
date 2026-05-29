import sys
import time
import os
import random
from multiprocessing import Pool, cpu_count

from tim_input import leer_servicios
from cst_input import leer_matriz_costos

# ==============================================================================
# VARIABLES GLOBALES COMPARTIDAS (MEMORIA OPTIMIZADA)
# ==============================================================================
servicios = None
matriz_plana = None
num_depositos = 0
num_servicios = 0
columnas_totales = 0

def inicializar_proceso_hijo(servicios_padre, matriz_padre, num_dep_padre, num_ser_padre):
    global servicios, matriz_plana, num_depositos, num_servicios, columnas_totales
    servicios = servicios_padre
    num_depositos = num_dep_padre
    num_servicios = num_ser_padre
    columnas_totales = num_servicios + num_depositos
    
    if isinstance(matriz_padre[0], list):
        matriz_plana = []
        for fila in matriz_padre:
            matriz_plana.extend(fila)
    else:
        matriz_plana = matriz_padre

# ==============================================================================
# EVALUADOR DE RUTAS
# ==============================================================================
def calcular_costo_y_factibilidad_ruta(ruta):
    if not ruta:
        return True, 0
    M = 100000000
    costo_total = 0
    
    local_servicios = servicios
    local_matriz = matriz_plana
    local_num_depositos = num_depositos
    cols = columnas_totales
    
    for i in range(len(ruta) - 1):
        id_j = ruta[i]
        id_k = ruta[i+1]
        
        if local_servicios[id_j]['t_fin'] > local_servicios[id_k]['t_inicio']:
            return False, float('inf')
            
        fila = id_j + local_num_depositos
        col = id_k + local_num_depositos
        costo = local_matriz[fila * cols + col]
        
        if costo >= M:
            return False, float('inf')
        costo_total += costo
        
    return True, costo_total

# ==============================================================================
# VND ENFOCADO EXCLUSIVAMENTE EN ELIMINAR CARROS
# ==============================================================================
def optimizar_itinerarios_vnd(rutas):
    mejora = True
    local_servicios = servicios
    
    while mejora:
        mejora = False
        rutas.sort(key=len) # Atacar siempre las rutas con menos viajes
        
        # --- OPERADOR 1: DISOLUCIÓN FORZADA DE RUTAS CORTAS ---
        for i in range(len(rutas)):
            if len(rutas[i]) == 0: continue
            ruta_origen = rutas[i]
            
            # Si la ruta tiene muchos viajes, no perdemos tiempo intentando romperla
            if len(ruta_origen) > 3: break 
            
            rutas_temp = [list(r) for idx, r in enumerate(rutas) if idx != i and len(r) > 0]
            viajes_reubicados = 0
            
            for v in ruta_origen:
                insertado = False
                t_ini_v = local_servicios[v]['t_inicio']
                
                for r_idx in range(len(rutas_temp)):
                    # Poda temporal rápida para evitar revisar rutas inviables
                    if t_ini_v < local_servicios[rutas_temp[r_idx][0]]['t_fin'] - 3600:
                        continue
                    for pos_ins in range(len(rutas_temp[r_idx]) + 1):
                        test_ruta = rutas_temp[r_idx][:pos_ins] + [v] + rutas_temp[r_idx][pos_ins:]
                        fact, _ = calcular_costo_y_factibilidad_ruta(test_ruta)
                        if fact:
                            rutas_temp[r_idx] = test_ruta
                            insertado = True
                            viajes_reubicados += 1
                            break
                    if insertado: break
                if not insertado: break
                
            if viajes_reubicados == len(ruta_origen):
                rutas = [r for r in rutas_temp if len(r) > 0]
                mejora = True
                break
                
        if mejora: continue

        # --- OPERADOR 2: CRUCE Y FUSIÓN DE ITINERARIOS ---
        if len(rutas) >= 3:
            for i in range(min(5, len(rutas))):
                if len(rutas[i]) == 0: continue
                for j in range(i + 1, min(15, len(rutas))):
                    for k in range(j + 1, min(25, len(rutas))):
                        combinados = rutas[i] + rutas[j] + rutas[k]
                        if len(combinados) > 8: continue
                        
                        ordenados = sorted(combinados, key=lambda x: local_servicios[x]['t_inicio'])
                        r1, r2 = [], []
                        exito = True
                        
                        for v in ordenados:
                            if not r1 or local_servicios[r1[-1]]['t_fin'] <= local_servicios[v]['t_inicio']:
                                r1.append(v)
                            elif not r2 or local_servicios[r2[-1]]['t_fin'] <= local_servicios[v]['t_inicio']:
                                r2.append(v)
                            else:
                                exito = False
                                break
                                
                        if exito and calcular_costo_y_factibilidad_ruta(r1)[0] and calcular_costo_y_factibilidad_ruta(r2)[0]:
                            rutas[i] = r1
                            rutas[j] = r2
                            rutas[k] = []
                            mejora = True
                            break
                    if mejora: break
                if mejora: break
                
    return [r for r in rutas if len(r) > 0]

# ==============================================================================
# CONSTRUCTOR COMPACTO ORIGINAL MEJORADO
# ==============================================================================
def construir_solucion_greedy_compacta(lista_ordenada):
    rutas = []
    M = 100000000
    local_servicios = servicios
    local_matriz = matriz_plana
    local_num_depositos = num_depositos
    cols = columnas_totales
    
    for idx_b in lista_ordenada:
        t_ini_b = local_servicios[idx_b]['t_inicio']
        mejor_costo = float('inf')
        mejor_ruta_idx = -1
        
        for idx_r, ruta in enumerate(rutas):
            idx_a = ruta[-1]
            if local_servicios[idx_a]['t_fin'] <= t_ini_b:
                fila = idx_a + local_num_depositos
                col = idx_b + local_num_depositos
                costo = local_matriz[fila * cols + col]
                
                if costo < M:
                    # Balancear el costo de la matriz y la holgura temporal
                    holgura = t_ini_b - local_servicios[idx_a]['t_fin']
                    eval_score = costo + (holgura * 0.5) 
                    if eval_score < mejor_costo:
                        mejor_costo = eval_score
                        mejor_ruta_idx = idx_r
                        
        if mejor_ruta_idx != -1:
            rutas[mejor_ruta_idx].append(idx_b)
        else:
            rutas.append([idx_b])
    return rutas

# ==============================================================================
# ILS CON PENALIZACIÓN EXTREMA POR CANTIDAD DE RUTAS
# ==============================================================================
def ejecutar_busqueda_isla(args):
    start_ordenado, semilla_id, t_limite_proceso = args
    t_inicio_isla = time.time()
    
    sol_actual = construir_solucion_greedy_compacta(start_ordenado)
    sol_actual = optimizar_itinerarios_vnd(sol_actual)
    
    c_act = sum(calcular_costo_y_factibilidad_ruta(r)[1] for r in sol_actual)
    # Penalización brutal: Cada ruta pesa 10 billones. El algoritmo matará carros antes que costos
    p_act = len(sol_actual) * 10000000000 + c_act
    
    random.seed(semilla_id)
    
    while (time.time() - t_inicio_isla) < t_limite_proceso:
        sol_mutada = [list(r) for r in sol_actual]
        bolsa_huerfanos = []
        
        # Estrategia de Ruina: Destruir a la fuerza las 4 rutas con menos tareas
        if len(sol_mutada) > 6:
            sol_mutada.sort(key=len)
            for _ in range(4):
                bolsa_huerfanos.extend(sol_mutada.pop(0))
        else:
            t_ruina_inicio = random.randint(12000, 50000)
            t_ruina_fin = t_ruina_inicio + 20000
            for r_idx in range(len(sol_mutada)):
                nueva_r = []
                for v in sol_mutada[r_idx]:
                    if t_ruina_inicio <= servicios[v]['t_inicio'] <= t_ruina_fin:
                        bolsa_huerfanos.append(v)
                    else:
                        nueva_r.append(v)
                sol_mutada[r_idx] = nueva_r
                
        sol_mutada = [r for r in sol_mutada if len(r) > 0]
        random.shuffle(bolsa_huerfanos)
        
        # Intento de reinserción forzada en las rutas que sobrevivieron
        for v in bolsa_huerfanos:
            insertado = False
            for r_idx in range(len(sol_mutada)):
                for pos_ins in range(len(sol_mutada[r_idx]) + 1):
                    test_ruta = sol_mutada[r_idx][:pos_ins] + [v] + sol_mutada[r_idx][pos_ins:]
                    if calcular_costo_y_factibilidad_ruta(test_ruta)[0]:
                        sol_mutada[r_idx] = test_ruta
                        insertado = True
                        break
                if insertado: break
            if not insertado:
                sol_mutada.append([v]) # Si no cabe, abre ruta temporalmente
                
        sol_refinada = optimizar_itinerarios_vnd(sol_mutada)
        c_ref = sum(calcular_costo_y_factibilidad_ruta(r)[1] for r in sol_refinada)
        p_ref = len(sol_refinada) * 10000000000 + c_ref
        
        if p_ref < p_act:
            sol_actual = sol_refinada
            p_act = p_ref
            
    return sol_actual

# ==============================================================================
# MAIN PRINCIPAL
# ==============================================================================
if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit()

    ruta_tim = sys.argv[1]
    ruta_cst = sys.argv[2]
    ruta_salida = sys.argv[3]

    t_global_inicio = time.time()

    caso_servicios = leer_servicios(ruta_archivo=ruta_tim)
    caso_matriz_costos = leer_matriz_costos(ruta_archivo=ruta_cst)
    
    servicios_padre = caso_servicios['servicios']
    matriz_padre = caso_matriz_costos['costos']
    num_servicios_padre = caso_servicios['num_servicios']
    num_depositos_padre = caso_servicios['num_depositos']
    
    inicializar_proceso_hijo(servicios_padre, matriz_padre, num_depositos_padre, num_servicios_padre)
    
    lista_ids = list(range(num_servicios))
    
    criterios_orden = [
        sorted(lista_ids, key=lambda x: servicios[x]['t_inicio']),
        sorted(lista_ids, key=lambda x: servicios[x]['t_fin'], reverse=True),
        sorted(lista_ids, key=lambda x: (servicios[x]['t_inicio'], servicios[x]['duracion'])),
        sorted(lista_ids, key=lambda x: servicios[x]['duracion'])
    ]
    
    num_nucleos = min(len(criterios_orden), cpu_count())
    t_disponible_isla = 26.0 - (time.time() - t_global_inicio)
    
    tareas = []
    for i, orden in enumerate(criterios_orden[:num_nucleos]):
        tareas.append((orden, i * 850, t_disponible_isla))
        
    with Pool(processes=num_nucleos, 
              initializer=inicializar_proceso_hijo, 
              initargs=(servicios, matriz_plana, num_depositos, num_servicios)) as pool:
        resultados = pool.map(ejecutar_busqueda_isla, tareas)
        
    mejor_solucion = None
    mejor_peso_global = float('inf')
    
    for sol in resultados:
        costo_sol = 0
        for r in sol:
            _, c_ruta = calcular_costo_y_factibilidad_ruta(r)
            costo_sol += c_ruta
            
        peso_sol = len(sol) * 10000000000 + costo_sol
        if peso_sol < mejor_peso_global:
            mejor_peso_global = peso_sol
            mejor_solucion = sol

    if os.path.exists(ruta_salida):
        try: os.remove(ruta_salida)
        except: pass

    with open(ruta_salida, "w") as f:
        for r in mejor_solucion:
            f.write(" ".join(str(idx) for idx in r) + "\n")
            
    t_final_script = time.time()
    print("\n=== OPTIMIZACIÓN ENFOCADA EN FLOTA TERMINADA ===")
    print("Vehículos finales legal :", len(mejor_solucion))
    print("Tiempo exacto tomado    :", round(t_final_script - t_global_inicio, 3), "segundos")