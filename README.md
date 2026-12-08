# Resolução Paralela de Lotes de Sudoku em Memória Partilhada

Projeto desenvolvido no âmbito da unidade curricular de **Programação Paralela e Concorrente (PPC)** do Mestrado em Engenharia Informática (FCUL).

## Objetivo

Avaliar o impacto de diferentes **estratégias de escalonamento** e **granularidades de tarefa (*chunking*)** na resolução paralela de lotes heterogéneos de puzzles Sudoku em memória partilhada (Kotlin/JVM). O estudo compara dois algoritmos de resolução com comportamentos computacionais distintos:

* **Backtracking Simples (`BruteForceSolver`):** Procura exaustiva com elevada variância no tempo de execução consoante a dificuldade do puzzle.
* **SAT Solver (`SatSolver`):** Resolução baseada em satisfação booleana (CNF) e propagação unitária.

---

## Arquitetura Paralela

O problema segue o paradigma **Bag-of-Tasks** (*embarrassingly parallel*), onde cada puzzle é independente:

1. **Particionamento (*Chunking*):** Os puzzles são ordenados segundo a estratégia escolhida e agrupados em blocos de tamanho fixo (`chunkSize` $\in \{1, 4, 8, 16\}$). A cada *chunk* é atribuída uma prioridade média com base na dificuldade dos puzzles que contém.
2. **Fila Partilhada (`BlockingQueue`):** Uma fila concorrente segura (*thread-safe*) armazena os *chunks* a processar, permitindo balanceamento dinâmico de carga (*dynamic load balancing*).
3. **Pool de Workers (`ExecutorService`):** Um conjunto fixo de $N$ *threads* (`threads` $\in \{1, 2, 4, 8, 12\}$) retira *chunks* da fila continuamente até esta ficar vazia.
4. **Sincronização de Medição (`Semaphore`):** São utilizados dois semáforos (`readySem` e `startSem`) como barreira de partida, garantindo que todas as *threads* instanciam o seu *solver* antes de o cronómetro (`measureNanoTime`) iniciar.

---

## Estratégias de Escalonamento Testadas

| Estratégia | Estrutura de Dados | Ordem de Execução | Objetivo |
| :--- | :--- | :--- | :--- |
| **`sequential`** | Lista simples | Sequencial (1 *thread*) | *Baseline* para cálculo de *speedup*. |
| **`dynamic`** | `LinkedBlockingQueue` (FIFO) | Aleatória (baralhada com *seed*) | Balanceamento dinâmico sem informação de custo. |
| **`difficulty_informed`** | `PriorityBlockingQueue` | Dificuldade **Decrescente** (LPT) | Executar tarefas pesadas primeiro para evitar cauda longa (*stragglers*). |
| **`difficulty_informed_asc`** | `PriorityBlockingQueue` | Dificuldade **Ascendente** | Grupo de controlo para evidenciar o impacto negativo do desequilíbrio de carga no final. |

---

## Estrutura do Repositório

* `Lote.kt` — Geração paralela, persistência e leitura de lotes de puzzles Sudoku (`EASY`, `MEDIUM`, `HARD`, `VERY_HARD`) utilizando a biblioteca *Kudoku*.
* `Solver.kt` — Fábrica de *solvers* (`BRUTE_FORCE` e `SAT`).
* `Strategy.kt` — Definição dos *chunks* e implementação das políticas de ordenação e filas concorrentes.
* `Executor.kt` — Criação de *chunks* e motor de execução paralela com barreira de semáforos.
* `PuzzleBreakdown.kt`: Registo e inspeção das métricas de tempo individuais por puzzle e por categoria de dificuldade.
* `Main.kt` — Orquestração dos *benchmarks* (aquecimento da JVM, aleatorização de configurações, 30 repetições) e exportação para `results/benchmark.csv`.

---

## Como Executar

1. **Pré-requisitos:** JDK 17+ e Kotlin/Gradle ou Maven configurado com a dependência `io.github.ilikeyourhat:kudoku`.
2. **Correr o Benchmark:** Executar a função `main()` em `Main.kt`.
    * Na primeira execução, é gerado o ficheiro `data/batch_100.csv` com 100 puzzles (25 por categoria de dificuldade) para garantir reprodutibilidade entre experiências.
    * Os tempos de execução (em milissegundos) são guardados em `results/benchmark.csv`.