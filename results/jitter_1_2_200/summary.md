| Escenario | Runs | Tiempo de elección (ticks) media ± sd [min–max] | Mensajes enviados media ± sd [min–max] | Enviados por nodos vivos | Enviados por el líder aislado | Mensajes entregados (media) | RV / RVR / AE / AER enviados | Runs con >1 candidato | Runs con >1 término | ≤1 líder por término |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline (3 réplicas) | 200 | 191.5 ± 29.7 [153–290] | 8.1 ± 0.7 [8–12] | 8.1 | 0 | 6.3 | 2.1 / 2.1 / 2 / 2 | 6 | 0 | 200/200 |
| Escenario 1 (5 réplicas) | 200 | 179.2 ± 22.4 [152–280] | 16.5 ± 1.9 [16–24] | 16.5 | 0 | 13.3 | 4.2 / 4.2 / 4 / 4 | 12 | 0 | 200/200 |
| Escenario 2 (3 réplicas, caída del líder) | 200 | 200.8 ± 53.4 [103–505] | 13.3 ± 2.8 [10–32] | 6.1 | 7.2 | 3.1 | 2.1 / 1.0 / 9.2 / 1 | 4 | 4 | 200/200 |
