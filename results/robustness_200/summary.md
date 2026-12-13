| Escenario | Runs | Tiempo de elección (ticks) media ± sd [min–max] | Mensajes enviados media ± sd [min–max] | Enviados por nodos vivos | Enviados por el líder aislado | Mensajes entregados (media) | RV / RVR / AE / AER enviados | Runs con >1 candidato | Runs con >1 término | ≤1 líder por término |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline (3 réplicas) | 200 | 190.9 ± 29.8 [152–290] | 8.0 ± 0.4 [8–12] | 8.0 | 0 | 6.0 | 2.0 / 2.0 / 2 / 2 | 2 | 0 | 200/200 |
| Escenario 1 (5 réplicas) | 200 | 178.4 ± 22.4 [152–279] | 16.3 ± 1.5 [16–24] | 16.3 | 0 | 12.3 | 4.1 / 4.1 / 4 / 4 | 7 | 0 | 200/200 |
| Escenario 2 (3 réplicas, caída del líder) | 200 | 204.0 ± 37.1 [152–299] | 13.3 ± 1.5 [12–18] | 6 | 7.3 | 3 | 2 / 1 / 9.3 / 1 | 0 | 0 | 200/200 |
