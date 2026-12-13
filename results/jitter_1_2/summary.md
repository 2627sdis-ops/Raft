| Escenario | Runs | Tiempo de elección (ticks) media ± sd [min–max] | Mensajes enviados media ± sd [min–max] | Enviados por nodos vivos | Enviados por el líder aislado | Mensajes entregados (media) | RV / RVR / AE / AER enviados | Runs con >1 candidato | Runs con >1 término | ≤1 líder por término |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline (3 réplicas) | 10 | 188.3 ± 21.5 [153–213] | 8.4 ± 1.3 [8–12] | 8.4 | 0 | 6.6 | 2.2 / 2.2 / 2 / 2 | 1 | 0 | 10/10 |
| Escenario 1 (5 réplicas) | 10 | 182.5 ± 19.4 [152–212] | 16.8 ± 2.5 [16–24] | 16.8 | 0 | 13.5 | 4.4 / 4.4 / 4 / 4 | 1 | 0 | 10/10 |
| Escenario 2 (3 réplicas, caída del líder) | 10 | 213.1 ± 54.9 [125–299] | 13.8 ± 2.4 [10–18] | 6 | 7.8 | 3 | 2 / 1 / 9.8 / 1 | 0 | 0 | 10/10 |
