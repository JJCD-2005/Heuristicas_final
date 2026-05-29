# Librerías del sistema
import pprint as pp
import time
import os
import sys
from copy import copy
from typing import Dict, List

# Función para leer los archivos .cst de la librería de Mateo Fischetti:
# -> Estos archivos especifican el número máximo de vehículos, costo de transición entre servicios
#    y restricciones adicionales de transición
# -> Si D es el número de depósitos, Las primeras D filas y columnas corresponden a transiciones relacionadas al depósito
# -> ruta_archivo puede ser una ruta completa, partirla según separador del sistema

def leer_matriz_costos(ruta_archivo:str)->dict:
    
    # Valor para transición infactible y bucles
    M = 100000000
    
    # Preparar el diccionario con toda la información y colección de servicios
    caso_matriz_costos:dict = {
        # -- Propiedades Comunes --------
        'nombre_caso':'',
        'num_depositos':0,
        'num_servicios':0,
        'variante':'',
        # -------------------------------
        'max_vehiculos':0,        
        'vehiculos_por_deposito':[],                
        'costos':[],
    }
    
    # Extraer información técnica del nombre del archivo
    cabeza_ruta, nombre_archivo_caso = os.path.split(ruta_archivo)
    
    # Quitar la extensión
    caso_matriz_costos['nombre_caso'] = os.path.splitext(nombre_archivo_caso)[0]        
    
    # Obtener la información del nombre del caso
    info_caso = caso_matriz_costos['nombre_caso'].split("-")
    caso_matriz_costos['num_depositos'] = int(info_caso[0])
    caso_matriz_costos['num_servicios'] = int(info_caso[1])
    caso_matriz_costos['variante'] = info_caso[2]
    
    # Calcular dimensión de la matriz de costos y reservar el espacio en el diccionario / objeto
    dimension = caso_matriz_costos['num_depositos'] + caso_matriz_costos['num_servicios'] 
    # caso_matriz_costos['costos'] = [[M for _ in range(dimension)] for _ in range(dimension)] # Asumir todos infactibles    
    caso_matriz_costos['costos'] = [[-1 for _ in range(dimension)] for _ in range(dimension)] # Asumir todos infactibles    
    
    
    # Abrir el archivo y empezar a acumular información
    with open(ruta_archivo) as file:
        
        # Solamente realizar una lectura de las líneas del archivo
        listado_lineas = file.readlines()
        
        # Extraer información de la primera línea correspondiente a los vehículos por depósito y totales
        # Recordar validación necesaria en las instancias con más de tres depósitos, que usa una siguiente línea
        cinco_depositos:int = 1 if caso_matriz_costos['num_depositos'] > 3 else 0        
        
        if not cinco_depositos:
            primera_linea = listado_lineas[0].strip().split()        
            for d in range(caso_matriz_costos['num_depositos']):
                
                # Corrimiento de dos posiciones para saltar el número de depósitos y servicios que ya han sido obtenidos del nombre del archivo
                caso_matriz_costos['vehiculos_por_deposito'].append(int(primera_linea[d+2]))
                caso_matriz_costos['max_vehiculos'] += caso_matriz_costos['vehiculos_por_deposito'][-1]
        else:
            # Más de tres depósitos
            primera_linea = listado_lineas[0].strip().split()        
            segunda_linea = listado_lineas[1].strip().split()
            for d in range(caso_matriz_costos['num_depositos']):
                
                # Contemplar la posibilidad de que sean más de 3 depósitos variable (5, 6, 7, etc)
                if d < caso_matriz_costos['num_depositos'] - len(segunda_linea):                    
                    # Corrimiento de dos posiciones para saltar el número de depósitos y servicios que ya han sido obtenidos del nombre del archivo
                    caso_matriz_costos['vehiculos_por_deposito'].append(int(primera_linea[d+2]))
                    caso_matriz_costos['max_vehiculos'] += caso_matriz_costos['vehiculos_por_deposito'][-1]
                else:                    
                    # Calcular el índice de la segunda línea con lo que ha sido cubierto en el proceso de carga
                    d_2 = len(primera_linea) - 2 - d                    
                    caso_matriz_costos['vehiculos_por_deposito'].append(int(segunda_linea[d_2]))
                    caso_matriz_costos['max_vehiculos'] += caso_matriz_costos['vehiculos_por_deposito'][-1]                
            
                        
        # Índices para carga row-wise de la matriz de costos
        i_costo = 0
        j_costo = 0
                  
        # Recorrer todas las líneas cargadas del archivo
        for i,linea_string in enumerate(listado_lineas):
            
            # Evitar la primera línea, ya fue cargada su información
            if i == 0:
                continue
            
            # Evitar también la segunda línea cuando son más de tres depósitos porque es información de los depósitos disponibles
            if i == 1 and cinco_depositos:
                continue
            
            # Procesamiento de la linea            
            listado_costos = linea_string.strip().split()            
            
            # Recorrer cada uno de los costos
            for ii in range(len(listado_costos)):
                
                costo_precargado = int(listado_costos[ii])                
                
                # if costo_precargado == 0 or costo_precargado == M or i_costo == j_costo:
                if costo_precargado == 0 or costo_precargado == M:
                    caso_matriz_costos['costos'][i_costo][j_costo] = M
                else:
                    caso_matriz_costos['costos'][i_costo][j_costo] = costo_precargado                
                    
                # Revisar si la fila no ha finalizado para pasar al siguiente costo / transición
                if j_costo + 1 < dimension :
                    j_costo += 1
                # Fila finalizada
                else:
                    i_costo += 1  # Siguiente fila
                    j_costo = 0  # Reiniciar columnas
    
    # Retornar el diccionario / objeto con los costos de transición de la instancia e información de vehículos por depósito
    return caso_matriz_costos