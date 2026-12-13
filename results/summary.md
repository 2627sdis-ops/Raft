| Escenario | Runs | Tiempo de elección (ticks) media ± sd [min–max] | Mensajes enviados media ± sd [min–max] | Enviados por nodos vivos | Enviados por el líder aislado | Mensajes entregados (media) | RV / RVR / AE / AER enviados | Runs con >1 candidato | Runs con >1 término | ≤1 líder por término |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline (3 réplicas) | 10 | 188 ± 21.6 [152–213] | 8 ± 0.0 [8–8] | 8 | 0 | 6 | 2 / 2 / 2 / 2 | 0 | 0 | 10/10 |
| Escenario 1 (5 réplicas) | 10 | 181.8 ± 19.4 [152–211] | 16 ± 0.0 [16–16] | 16 | 0 | 12 | 4 / 4 / 4 / 4 | 0 | 0 | 10/10 |
| Escenario 2 (3 réplicas, caída del líder) | 10 | 212.9 ± 50.8 [155–299] | 13.8 ± 2.2 [12–18] | 6 | 7.8 | 3 | 2 / 1 / 9.8 / 1 | 0 | 0 | 10/10 |
