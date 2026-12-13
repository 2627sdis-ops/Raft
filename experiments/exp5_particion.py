"""EXPERIMENTO 5 · Partición de red y curación (unos 10 segundos).

    python experiments/exp5_particion.py

5 nodos; partition() durante 1000 ticks y después heal(). Caso a: el líder queda en la minoría (2 | 3).
Caso b: el líder queda en la mayoría y 2 seguidores quedan aislados.
Salida: results/extras/partition/, results/extras/partition.png
"""
from comun import lanzar

lanzar("experiments/extras.py", "partition", "--runs", "200")
lanzar("experiments/plot_extras.py", "partition")
print("\nExperimento 5 terminado: results/extras/partition/summary.csv y results/extras/partition.png")
