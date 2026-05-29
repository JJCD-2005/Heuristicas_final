# Librerías del sistema
import pprint as pp
import time
import os
import sys
from copy import copy
from typing import Dict, List

# Función para leer los archivos .tim de la librería de Mateo Fischetti:
# -> Estos archivos ofrecen al ventana de tiempo del servicio
# -> t_inicio y t_final
# -> ruta_archivo puede ser una ruta completa, partirla según separador del sistema

def leer_servicios(ruta_archivo:str)->dict:
    
    # Preparar el diccionario con toda la información y colección de servicios
    caso_servicios:dict = {
        'ruta_archivo':ruta_archivo,        
        'nombre_caso':'',        
        'num_depositos':0,
        'num_servicios':0,
        'variante':'',
        'servicios':[],
    }
    
    # Extraer información técnica del nombre del archivo
    cabeza_ruta, nombre_archivo_caso = os.path.split(ruta_archivo)
    
    # Quitar la extensión
    caso_servicios['nombre_caso'] = os.path.splitext(nombre_archivo_caso)[0]        
    
    # Obtener la información del nombre del caso
    info_caso = caso_servicios['nombre_caso'].split("-")
    caso_servicios['num_depositos'] = int(info_caso[0])
    caso_servicios['num_servicios'] = int(info_caso[1])
    caso_servicios['variante'] = info_caso[2]   
    
    # Preparar la colección de servicios del diccionario / objeto del caso
    caso_servicios['servicios'] = [
        {            
            't_inicio':-1,
            't_fin':-1,
            'duracion':-1,            
        }
        for _ in range(caso_servicios['num_servicios'])                    
    ]
    
    # Abrir el archivo y empezar a acumular información
    with open(ruta_archivo) as file:
        
        # Solamente realizar una lectura de las líneas del archivo
        listado_lineas = file.readlines()
                        
        # Banderas para la descarga de la información del archivo en el diccionario / objeto de servicios
        # numero_tiempos_linea_archivo = len(listado_lineas[0].strip().split()) # Obtener el número de tiempos de inicio por línea en el archivo (difiere del número de viajes) 
        indice_servicios = 0
                  
        # Recorrer todas las líneas cargadas del archivo
        for linea_string in listado_lineas:            
            
            # Procesamiento de la linea            
            listado_tiempos = linea_string.strip().split()            
            
            # Recorrer cada uno de los
            for ii in range(len(listado_tiempos)):
                
                # Solamente carga de tiempos de inicio
                if indice_servicios < caso_servicios['num_servicios']:
                    
                    # Cargar tiempo de inicio en el primer barrido
                    caso_servicios['servicios'][indice_servicios]['t_inicio'] =  int(listado_tiempos[ii])
                
                else:
                    
                    # Calcular el índice para los tiempos de finalización de los mismos num_servicios
                    indice_segundo_barrido = indice_servicios - caso_servicios['num_servicios']                     
                    
                    # Cargar tiempo de finalización y duración en el segundo barrido
                    caso_servicios['servicios'][indice_segundo_barrido]['t_fin'] = int(listado_tiempos[ii])
                    
                    t_inicio = caso_servicios['servicios'][indice_segundo_barrido]['t_inicio']
                    t_fin = caso_servicios['servicios'][indice_segundo_barrido]['t_fin']
                    caso_servicios['servicios'][indice_segundo_barrido]['duracion'] = t_fin - t_inicio  
                    
                # Mover el índice de servicios cada vez que se haga una carga de la línea
                indice_servicios += 1                                     
    
    # Retornar el diccionario / objeto con toda la información de la instancia
    return caso_servicios