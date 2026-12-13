"""EXPERIMENTO 4 · Pérdida de mensajes del 0 al 50 % (unos 10 segundos).

    python experiments/exp4_perdidas.py

5 nodos; pérdida con el drop_rate del simulador. Mide la primera elección, cambios de líder sin caída
durante 1000 ticks de funcionamiento normal y la reelección tras tirar al líder.
Salida: results/extras/loss/, results/extras/loss.png
"""
from comun import lanzar

lanzar("experiments/extras.py", "loss", "--runs", "200")
lanzar("experiments/plot_extras.py", "loss")
print("\nExperimento 4 terminado: results/extras/loss/summary.csv y results/extras/loss.png")
