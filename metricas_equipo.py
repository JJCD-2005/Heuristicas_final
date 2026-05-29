import json
import pprint as pp
import os
import sys

# Función para cargar información de las métricas
def cargar_metricas(ruta_archivo:str)->tuple:
    
    # Leer archivo con una única línea
    with open(ruta_archivo) as f:
        linea = f.readline().strip()

    # Separar en pares clave=valor
    tokens = linea.split()

    # Convertir a diccionario
    valores = {}
    for token in tokens:
        clave, valor = token.split("=")
        if clave == "MaxRSS":
            valores[clave] = int(valor.replace("KB", ""))
        else:
            valores[clave] = float(valor)

    # Acceso a los valores
    U = valores["U"]
    S = valores["S"]
    MaxRSS = valores["MaxRSS"]
    
    # Retornar la tupla con los valores de interés
    return U,S,MaxRSS
    

# Sección principal
if __name__ == "__main__":
    
    # Indicadores generales
    numero_factibles:int = 0
    numero_total_vehiculos:int = 0
    tiempo_total_computo:float = 0  # segundos
    memoria_total_consumida:int = 0  # kilobytes
    costo_total_acumulado:int = 0  # unidades monetarias
    
    # Ruta del listado de instancias base donde se hizo el benchmark
    ruta_archivo_instancias = sys.argv[1]
    
    # Ruta de la carpeta donde se colocaron métricas y soluciones
    ruta_soluciones = sys.argv[2]
    
    # Obtener el listado de nombres de las instancias
    listado_instancias = []
    with open(ruta_archivo_instancias, "r") as f:
        listado_instancias = f.readlines()   
        
    # Acumular la información correspondiente a cada instancia
    for linea_instancia in listado_instancias:
        
        # Limpiar la línea donde está el nombre de la instancia para acumular
        instancia = linea_instancia.strip()
        
        # Cargar el informe
        informe_instancia:dict        
        with open(os.path.join(ruta_soluciones, f"{instancia}_informe.json") , 'r') as f:            
            informe_instancia = json.load(f) 
    
        # Acumular el número de instancias factibles
        numero_factibles += informe_instancia['FACTIBLE']

        # Acumular el número total de vehículos utilizados
        numero_total_vehiculos += informe_instancia['numero_vehiculos']
        
        # Carga de métricas
        U,S,MaxRSS = cargar_metricas(os.path.join(ruta_soluciones, f"{instancia}.metricas"))
        
        # Acumular el tiempo total de cómputo      
        tiempo_total_computo += U+S

        # Acumular la memoria total utilizada
        memoria_total_consumida += MaxRSS
        
        # Costo total acumulado
        costo_total_acumulado += informe_instancia['costo_acumulado']
        
        # # Salida de diagnóstico
        # print()
        # print(f"instancia -> {instancia}")
        # print(f"solucion factible -> {informe_instancia['FACTIBLE']}")
        # print(f"numero vehículos -> {informe_instancia['numero_vehiculos']}")
        # print(f"U -> {U}")
        # print(f"S -> {S}")
        # print(f"MaxRSS -> {MaxRSS}")
        # print()
        # input()
        
    # Construir el diccionario y guardar en archivo JSON
    consolidado_raking = {
        'numero_factibles': numero_factibles,
        'numero_total_vehiculos': numero_total_vehiculos,
        'tiempo_total_computo': tiempo_total_computo,
        'memoria_total_consumida': memoria_total_consumida,
        'costo_total_acumulado': costo_total_acumulado
    }
    with open(os.path.join(ruta_soluciones, "consolidado_ranking.json"), "w", encoding="utf-8") as f:
        json.dump(consolidado_raking, f, indent=4, ensure_ascii=False)   
    
    
    
    
    
    
    
    
    
    
    

