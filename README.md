# SDIS – Assignment 9: Raft, Leader Election and Recovery

Experimentos de elección de líder en Raft sobre el simulador **raft-py**.

## Cómo ejecutar los experimentos (uno a uno)

Requisitos: Python 3.10 o superior y `matplotlib` (para las gráficas). `pytest` es opcional.
Ejecutad los comandos desde esta carpeta (la que contiene `experiments/`).

```bash
pip install -r requirements.txt
python -m pytest tests                       # tests originales de raft-py: 12 passed

python experiments/exp1_escenarios.py        # 1. Escenarios principales del enunciado   (segundos)
python experiments/exp2_escalado.py          # 2. Escalado de 3 a 501 nodos              (~5 min)
python experiments/exp3_latencia.py          # 3. Latencia variable, 1 o 2 ticks         (~3 min)
python experiments/exp4_perdidas.py          # 4. Pérdida de mensajes, 0–50 %            (~15 s)
python experiments/exp5_particion.py         # 5. Partición de red y curación            (~5 s)
```

Cada script regenera los datos (CSV) y la gráfica de su experimento en `results/`. Se pueden lanzar en cualquier
orden. La simulación es **determinista**: con las mismas semillas se obtienen exactamente los mismos números.

Para ver una elección paso a paso (mensajes y cambios de estado, tick a tick):

```bash
python experiments/trace_example.py --scenario s2      # baseline | s1 | s2
```

## Implementación reutilizada

- **raft-py**, de Saulo Duttra: https://github.com/sauloduttra/raft-py (licencia MIT, commit `22a7f69`).
  Las carpetas `raft/`, `tests/` y `examples/` son copias **sin modificar** del repositorio original.
- Sigue la Figura 2 de Ongaro & Ousterhout (2014), *In Search of an Understandable Consensus Algorithm*.
- Supuestos del simulador: tiempo **virtual** en *ticks*; latencia fija (1 tick) y sin pérdidas por defecto;
  timeout de elección aleatorio uniforme entre 150 y 300 ticks; latido cada 50 ticks; cada nodo con un RNG de
  semilla `seed*1000 + id`.
- Los fallos se provocan siempre con las primitivas del simulador: `net.isolate(id)` (caída del líder),
  `partition()`/`heal()` (partición) y `drop_rate` (pérdida de mensajes).

Solo se ha añadido código de experimentación en `experiments/`. El protocolo no se ha tocado.

## Cómo se mide

- **Tiempo de elección:** ticks simulados desde el inicio (o la caída) hasta que un nodo vivo pasa a líder.
- **Mensajes de control:** subclase `CountingNetwork` que envuelve `send()` y `tick()` sin cambiar su comportamiento.
  Se cuentan RequestVote (RV), su respuesta (RVR), AppendEntries/latido (AE) y su respuesta (AER). **Enviados** =
  todas las llamadas a `send()`, incluidas las que la red descarta; **entregados** = los que llegan al destino.
- **Corrección:** `SafetyMonitor` registra en cada tick qué nodos son líderes y de qué término; el invariante es
  **como máximo un líder por término**, comprobado durante toda la ejecución y 500 ticks más.

## Experimento 1 · Escenarios principales (los que pide el enunciado)

| Escenario | Réplicas | Qué se mide |
|---|---|---|
| Baseline | 3 | Elección desde el arranque en frío |
| Escenario 1 | 5 | Elección desde el arranque en frío |
| Escenario 2 | 3 | Se elige líder, 100 ticks de funcionamiento, se aísla al líder y se mide la **reelección** |

10 semillas por escenario (1–10) y prueba de robustez con 200.

| Escenario | Tiempo de elección (ticks) | Mensajes enviados | …de nodos vivos | …del líder aislado | Entregados | RV / RVR / AE / AER | ≤1 líder/término |
|---|---|---|---|---|---|---|---|
| Baseline (3) | 188,0 ± 21,6 [152–213] | 8 | 8 | 0 | 6 | 2 / 2 / 2 / 2 | 10/10 |
| Escenario 1 (5) | 181,8 ± 19,4 [152–211] | 16 | 16 | 0 | 12 | 4 / 4 / 4 / 4 | 10/10 |
| Escenario 2 (3, caída) | 212,9 ± 50,8 [155–299] | 13,8 [12–18] | 6 | 7,8 | 3 | 2 / 1 / 9,8 / 1 | 10/10 |

![comparación](results/comparison.png)

Teoría: una elección con un solo candidato cuesta **4(N−1)** mensajes; el tiempo es el mínimo de k temporizadores
uniformes en [150, 300] más 2 ticks: **150 + 150/(k+1) + 2** (189,5 con 3 nodos, 177 con 5, 202 en la
reelección). Con 200 semillas: 190,9 / 178,4 / 204,0.

## Experimentos adicionales (200 semillas)

| # | Experimento | Script | Conclusión principal |
|---|---|---|---|
| 2 | Escalado de 3 a 501 nodos | `exp2_escalado.py` | El tiempo se estabiliza en 152 ticks (timeout mínimo + 2). Con orden de llegada aleatorio aparecen votos divididos a partir de ~31–51 nodos y empeora (465 ticks con 501) |
| 3 | Latencia variable (1 o 2 ticks) | `exp3_latencia.py` | Tiempo medio casi igual (191,5 frente a 190,9), pero aparecen votos divididos en la reelección (4 de 200) |
| 4 | Pérdida de mensajes (0–50 %) | `exp4_perdidas.py` | Hasta 10 % casi sin efecto; con 30 % la reelección dobla su tiempo y el 42 % de las ejecuciones cambia de líder sin caídas |
| 5 | Partición 2 \| 3 y curación | `exp5_particion.py` | La minoría nunca elige líder. Si el líder queda en la mayoría, los aislados inflan su término y al volver lo derrocan (198/200): lo que evita la extensión Pre-Vote |

Opciones de los scripts que no modifican el protocolo: `--jitter 1,2` (cada mensaje tarda 1 o 2 ticks) y
`--shuffle` (orden aleatorio de los mensajes que llegan en el mismo tick).

En **todas** las ejecuciones (12.360) hubo como máximo un líder por término.

## Limitaciones

- Red simulada; tiempos en ticks, no en milisegundos.
- La caída es un aislamiento de red (`isolate`), no la parada del proceso: el líder antiguo sigue activo.
- En el escenario 2 la caída ocurre siempre justo después de un latido: se mide el peor caso.
- No se mide la replicación del log ni la persistencia (fuera del alcance). La seguridad se comprueba empíricamente.

## Estructura

```
raft/                          paquete raft-py original (MIT), sin cambios
tests/, examples/              tests y demo originales, sin cambios
experiments/exp1_escenarios.py ... exp5_particion.py   un lanzador por experimento
experiments/runner.py          escenarios, conteo de mensajes, verificación de seguridad (--jitter opcional)
experiments/scaling.py         escalado de 3 a 501 nodos (--shuffle, --jitter opcionales)
experiments/extras.py          pérdida de mensajes y partición
experiments/trace_example.py   traza paso a paso de un ejemplo
experiments/plot*.py           gráficas
results/                       datos (CSV), resúmenes, gráficas y trazas
docs/                          memoria, explicación de los experimentos y guía de replicación (PDF)
```

## Uso de IA generativa

El código de `experiments/`, las figuras y los borradores de la documentación se han elaborado con ayuda de
un asistente de IA generativa (Claude, de Anthropic); el equipo los ha revisado y ejecutado.
