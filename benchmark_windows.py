import os
import sys
import resource
import subprocess

# ==============================================================================
# BENCHMARK REAL: corre main.py y VALIDA con validador.py (sin métricas falsas)
# ------------------------------------------------------------------------------
# Por cada instancia ejecuta 4 corridas. En cada corrida:
#   1. Genera la solución con main.py.
#   2. Valida con validador.py -> escribe el _informe.json REAL (factibilidad,
#      vehículos y costo verdaderos).
#   3. Escribe el .metricas REAL (U, S y MaxRSS medidos con resource).
# Al final consolida con metricas_equipo.py.
# ==============================================================================

CARPETA_SALIDA = "salidas"
CONSTRUCTIVO = "main.py"
VALIDADOR = "validador.py"
ARCHIVO_INSTANCIAS = "instancias_benchmark_mayo19.input"

if not os.path.exists(ARCHIVO_INSTANCIAS):
    print(f"[-] Error: No se encuentra el archivo '{ARCHIVO_INSTANCIAS}'")
    sys.exit()

if not os.path.exists(CARPETA_SALIDA):
    os.makedirs(CARPETA_SALIDA)


def buscar_archivo_ruta(nombre_archivo):
    """Busca un archivo en la raíz o en cualquier subcarpeta del proyecto."""
    if os.path.exists(nombre_archivo):
        return nombre_archivo
    base = os.path.basename(nombre_archivo)
    for raiz, _carpetas, archivos in os.walk("."):
        if nombre_archivo in archivos:
            return os.path.join(raiz, nombre_archivo)
        if base in archivos:
            return os.path.join(raiz, base)
    return None


def metricas_proceso(rusage_antes, rusage_despues):
    """Devuelve (U, S, MaxRSS_KB) reales a partir de dos lecturas de rusage."""
    u = rusage_despues.ru_utime - rusage_antes.ru_utime
    s = rusage_despues.ru_stime - rusage_antes.ru_stime
    # ru_maxrss: en Linux viene en KB; en macOS en bytes.
    max_rss = rusage_despues.ru_maxrss
    if sys.platform == "darwin":
        max_rss = max_rss // 1024
    return u, s, max_rss


# Leer las instancias a evaluar
with open(ARCHIVO_INSTANCIAS, "r") as f:
    instancias = [line.strip() for line in f if line.strip() and not line.startswith("#")]

print("=======================================================================")
print("     BENCHMARK REAL: main.py + validador.py (métricas medidas)")
print("=======================================================================\n")

lista_instancias_evaluadas = []

for inst in instancias:
    inst_nombre = inst.replace("instancias/", "").replace(".tim", "").replace(".cst", "").strip()
    print(f"[->] Evaluando Instancia: {inst_nombre}")

    path_tim = buscar_archivo_ruta(f"{inst_nombre}.tim")
    path_cst = buscar_archivo_ruta(f"{inst_nombre}.cst")

    if not path_tim or not path_cst:
        print(f"    [X] No se encontró {inst_nombre}.tim o {inst_nombre}.cst.")
        continue

    print(f"    [+] TIM: {path_tim}")
    print(f"    [+] CST: {path_cst}")

    for i in range(1, 5):
        nombre_salida = f"{inst_nombre}_{i}"
        path_solucion = os.path.join(CARPETA_SALIDA, f"{nombre_salida}.solucion")
        path_metricas = os.path.join(CARPETA_SALIDA, f"{nombre_salida}.metricas")

        # 1. EJECUTAR EL ALGORITMO midiendo recursos reales del proceso hijo
        rusage_antes = resource.getrusage(resource.RUSAGE_CHILDREN)
        subprocess.run(
            ["python3", CONSTRUCTIVO, path_tim, path_cst, path_solucion],
            stdout=subprocess.DEVNULL,
        )
        rusage_despues = resource.getrusage(resource.RUSAGE_CHILDREN)
        U, S, MaxRSS = metricas_proceso(rusage_antes, rusage_despues)

        # 2. VALIDAR DE VERDAD: validador.py escribe {nombre_salida}_informe.json
        subprocess.run(
            ["python3", VALIDADOR, path_tim, path_cst, path_solucion],
            stdout=subprocess.DEVNULL,
        )

        # 3. ESCRIBIR EL .metricas REAL
        with open(path_metricas, "w") as mf:
            mf.write(f"U={U:.4f} S={S:.4f} E=0.0 MaxRSS={MaxRSS}KB\n")

        print(f"     Corrida {i}/4: U={U:.3f}s S={S:.3f}s MaxRSS={MaxRSS}KB")
        lista_instancias_evaluadas.append(nombre_salida)
    print("-" * 71)

print("\n=======================================================================")
print("[PASO 2/2] CONSOLIDANDO MÉTRICAS REALES (metricas_equipo.py)")
print("=======================================================================\n")

TEMP_INPUT = "temp_evaluacion.input"
with open(TEMP_INPUT, "w") as tf:
    for item in lista_instancias_evaluadas:
        tf.write(f"{item}\n")

if os.path.exists("metricas_equipo.py"):
    subprocess.run(["python3", "metricas_equipo.py", TEMP_INPUT, CARPETA_SALIDA])
else:
    print("[-] Alerta: No se encuentra 'metricas_equipo.py'.")

if os.path.exists(TEMP_INPUT):
    os.remove(TEMP_INPUT)
