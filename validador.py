# Librerías del sistema
import pprint as pp
from typing import List, Dict, Tuple
import time
import random
import sys
import os
import csv
import json

# Módulos del lector
from tim_input import leer_servicios
from cst_input import leer_matriz_costos

# Función que revisa los archivos solución
# -> Infactibilidad en número de vehículos utilizado
# -> Infactibilidad de agendamiento de todos los servicio
# -> Infactibilidad de ventanas de tiempo de los servicios
# -> Infactibilidad sobre los costos asociados
# -> Cálculo del costo de la solución
def revisar_solucion(caso_servicios:dict,
                     caso_matriz_costos:dict,
                     ruta_archivo:str,
                     detalle_transciones_infactibles:int = 1)->dict:
    
    # Representación de infactibilidad
    M = 100000000
    
    # Inicialización de banderas de infactibilidad (se asumen factibilidad en todas las soluciones)
    infactibilidad_vehiculos_usados:int = 0
    infactibilidad_servicios_cubiertos: int = 0
    infactibilidad_ventanas_tiempo: int = 0
    infactibilidad_costos: int = 0  # Se refiere a transiciones prohibidas (puede ser por temas técnicos o de locación)
    
    # Variables principales para revisión de factibilidad
    num_servicios = caso_servicios['num_servicios']
    max_vehiculos = caso_matriz_costos['max_vehiculos']
    num_depositos = caso_servicios['num_depositos']
    
    # Preparar listado esperado de servicios
    listado_esperado = list(range(num_servicios))
    listado_servicios_cubiertos = []  # Estructura de datos para acumular los servicios de la solución
    
    # Estructura de datos con la solución completa / itinerarios construidos
    itinerarios = []
    
    # Costo de la solución
    costo_acumulado = 0
    
    # Abrir archivo para revisión directa de algunas infactibilidades y carga en estructuras de datos para posprocesamiento
    with open(ruta_archivo) as file:
                
        listado_lineas = file.readlines()
        
        # Revisión de factibilidad por número de vehículos
        if len(listado_lineas) > max_vehiculos:
            infactibilidad_vehiculos_usados = 1
            
        # Recorrer todas las líneas del archivo
        for i,linea in enumerate(listado_lineas):
            
            linea_limpia = linea.strip().split()
            itinerario_i = []
            
            for ii in range(len(linea_limpia)):                
                
                servicio_tipado = int(linea_limpia[ii])
                
                # Acumular en Cubiertos
                listado_servicios_cubiertos.append(servicio_tipado)
                
                # Acumular en el itinerario i-ésimo
                itinerario_i.append(servicio_tipado)
                
            # Acumular en la programación
            itinerarios.append(itinerario_i)
            
    # Teniendo completamente cargada la solución, proceder a revisar
    if sorted(listado_servicios_cubiertos) != listado_esperado:
        infactibilidad_servicios_cubiertos = 1
        
    # Revisar todas las transiciones
    listado_transiciones_infactibles = []
    for i, itinerario in enumerate(itinerarios):
        
        for ii in range(len(itinerario)-1):
            
            # Revisar transición del servicio j al servicio k
            servicio_j = itinerario[ii]
            servicio_k = itinerario[ii+1]
            
            # Infactibilidad en ventanas de tiempo
            c1 = caso_servicios['servicios'][servicio_j]['t_fin'] > caso_servicios['servicios'][servicio_k]['t_inicio']
            c1b = caso_servicios['servicios'][servicio_k]['t_fin'] < caso_servicios['servicios'][servicio_j]['t_inicio']
            if c1 and c1b:
                infactibilidad_ventanas_tiempo = 1
            
            # Condición técnica (infactibilidad en la matriz de costos)
            costo = caso_matriz_costos['costos'][servicio_j + num_depositos][servicio_k + num_depositos] 
            costo_acumulado += costo
            c2 = costo == M
            if c2:
                infactibilidad_costos = 1
                
                
            # Guardar detalle si es solicitado
            if detalle_transciones_infactibles and any([c1,c1b,c2]):
                listado_transiciones_infactibles.append({
                    'itinerario': i,
                    'j':servicio_j,
                    'k':servicio_k,
                    'ventana_j': (caso_servicios['servicios'][servicio_j]['t_inicio'],
                                  caso_servicios['servicios'][servicio_j]['t_fin']),                    
                    'ventana_k': (caso_servicios['servicios'][servicio_k]['t_inicio'],
                                  caso_servicios['servicios'][servicio_k]['t_fin']),                    
                    'costo':caso_matriz_costos['costos'][servicio_j + num_depositos][servicio_k + num_depositos],
                })
                
    # Revisión conjunta de banderas
    solucion_factible = 1
    if any([
        infactibilidad_vehiculos_usados,
        infactibilidad_servicios_cubiertos,
        infactibilidad_ventanas_tiempo,
        infactibilidad_costos,        
    ]):
        solucion_factible = 0    
    
    # Informe completo de la instancia
    informe = {
        'FACTIBLE': solucion_factible,
        'numero_vehiculos': len(itinerarios),
        'infactibilidad_vehiculos_usados': infactibilidad_vehiculos_usados,
        'infactibilidad_servicios_cubiertos': infactibilidad_servicios_cubiertos,
        'infactibilidad_ventanas_tiempo': infactibilidad_ventanas_tiempo,
        'infactibilidad_costos': infactibilidad_costos,        
        'numero_transiciones_infactibles': len(listado_transiciones_infactibles),
        'detalle_transiciones_infactibles': listado_transiciones_infactibles,
        'costo_acumulado':costo_acumulado,
    }
    
    # Retornar el informe de la revisión
    return informe


# Sección principal
if __name__ == '__main__':
    
    ruta_archivo_tim = sys.argv[1]    
    caso_servicios = leer_servicios(ruta_archivo=ruta_archivo_tim)    
    
    ruta_archivo_cst = sys.argv[2]
    caso_matriz_costos = leer_matriz_costos(ruta_archivo=ruta_archivo_cst)        
    
    ruta_archivo_solucion = sys.argv[3]
    informe = revisar_solucion( caso_servicios,
                                caso_matriz_costos,
                                ruta_archivo_solucion)    
    
    
    # Preparar el archivo de informe    
    base, ext = os.path.splitext(ruta_archivo_solucion)    
    nueva_ruta = base + "_informe.json"    
    with open(nueva_ruta, "w", encoding="utf-8") as f:
        json.dump(informe, f, indent=4, ensure_ascii=False)
    
    # # Salida de diagnóstico de servicios
    # pp.pprint(caso_servicios)
    
    # Salida de diagnóstico de matriz de costos y vehículos
    #pp.pprint(caso_matriz_costos)
    
    # with open(f"matriz_{caso_servicios['nombre_caso']}.csv", "w", newline="") as f:
    #     writer = csv.writer(f)
    #     writer.writerows(caso_matriz_costos['costos'])
    
    # Salida de diagnóstico del informe
    pp.pprint(informe)
    
    