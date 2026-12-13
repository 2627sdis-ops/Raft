"""EXPERIMENTO 1 · Escenarios principales del enunciado (unos segundos).

    python experiments/exp1_escenarios.py

Baseline (3 réplicas), Escenario 1 (5 réplicas) y Escenario 2 (3 réplicas, caída del líder),
con 10 semillas y la prueba de robustez con 200.
Salida: results/runs.csv, summary.csv, summary.md, comparison.png, robustness_200/, trace_*.txt
"""
from comun import lanzar

lanzar("experiments/runner.py", "--runs", "10")
lanzar("experiments/plot.py")
lanzar("experiments/runner.py", "--runs", "200", "--out", "results/robustness_200")
lanzar("experiments/plot.py", "--results", "results/robustness_200")
for sc in ("baseline", "s1", "s2"):
    lanzar("experiments/trace_example.py", "--scenario", sc, "--seed", "1", out=f"results/trace_{sc}_seed1.txt")
print("\nExperimento 1 terminado: results/summary.md y results/comparison.png")
