"""EXPERIMENTO 2 · Escalado de 3 a 501 nodos (unos 5 minutos).

    python experiments/exp2_escalado.py

Para cada N: elección, caída del líder a los 100 ticks y reelección. Se repite con orden de llegada
aleatorio de los mensajes del mismo tick (--shuffle).
Salida: results/scaling/, scaling_shuffle/ (10 semillas), scaling_200/, scaling_200_shuffle/,
        results/scaling_plot.png
"""
from comun import lanzar

lanzar("experiments/scaling.py", "--runs", "10", "--out", "results/scaling")
lanzar("experiments/scaling.py", "--runs", "10", "--shuffle", "--out", "results/scaling_shuffle")
lanzar("experiments/scaling.py", "--runs", "200", "--out", "results/scaling_200")
lanzar("experiments/scaling.py", "--runs", "200", "--shuffle", "--out", "results/scaling_200_shuffle")
lanzar("experiments/plot_scaling.py")
lanzar("experiments/plot_scaling.py", "--orig", "results/scaling", "--shuffle", "results/scaling_shuffle",
       "--out", "results/scaling_plot_10seeds.png")
print("\nExperimento 2 terminado: results/scaling_200/summary.csv y results/scaling_plot.png")
