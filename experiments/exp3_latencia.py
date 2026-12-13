"""EXPERIMENTO 3 · Latencia variable: cada mensaje tarda 1 o 2 ticks (unos 3 minutos).

    python experiments/exp3_latencia.py

Repite los tres escenarios y el escalado con latencia 1 o 2 ticks (--jitter 1,2).
La gráfica compara con la latencia fija, así que si faltan esos datos (experimentos 1 y 2) los genera.
Salida: results/jitter_1_2/, jitter_1_2_200/, scaling_200_jitter/, results/jitter_plot.png
"""
from comun import existe, lanzar

lanzar("experiments/runner.py", "--runs", "10", "--jitter", "1,2", "--out", "results/jitter_1_2")
lanzar("experiments/runner.py", "--runs", "200", "--jitter", "1,2", "--out", "results/jitter_1_2_200")
lanzar("experiments/scaling.py", "--runs", "200", "--jitter", "1,2", "--out", "results/scaling_200_jitter")
if not existe("results/robustness_200/runs.csv"):
    lanzar("experiments/runner.py", "--runs", "200", "--out", "results/robustness_200")
if not existe("results/scaling_200/summary.csv"):
    lanzar("experiments/scaling.py", "--runs", "200", "--out", "results/scaling_200")
if not existe("results/scaling_200_shuffle/summary.csv"):
    lanzar("experiments/scaling.py", "--runs", "200", "--shuffle", "--out", "results/scaling_200_shuffle")
lanzar("experiments/plot_jitter.py")
print("\nExperimento 3 terminado: results/jitter_1_2_200/summary.md y results/jitter_plot.png")
