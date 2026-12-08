import java.io.File
import kotlin.system.measureNanoTime

fun runSequential(puzzles: List<Puzzle>, solverType: SolverType): Long {
    // Inicializa o solver fora da medição de tempo, tal como no paralelo
    val solver = createSolver(solverType)
    return measureNanoTime {
        puzzles.forEach { solver.solve(it.sudoku) }
    }
}

fun main() {
    val puzzles = prepareBatch(File("data/batch_100.csv"), perCategory = 25)

    val repetitions = mapOf(SolverType.SAT to 30, SolverType.BRUTE_FORCE to 30)
    val strategies = listOf(Dynamic, DifficultyInformed, DifficultyInformedAsc)
    val chunkSizes = listOf(1, 4,8, 16)
    val threadCounts = listOf(1, 2, 4, 8, 12)

    val out = File("results/raw/benchmark.csv")
    out.parentFile.mkdirs()
    out.writeText("solver;strategy;chunkSize;threads;repetition;ms\n")

    for ((solverType, reps) in repetitions) {
        // Aquecimento da JVM (compilação JIT)
        val warmupSolver = createSolver(solverType)
        puzzles.take(40).forEach { warmupSolver.solve(it.sudoku) }

        for (rep in 1..reps) {
            // Execução sequencial (baseline) sobre o lote misto completo
            val seqMs = runSequential(puzzles, solverType) / 1e6
            out.appendText("$solverType;sequential;0;1;$rep;$seqMs\n")

            // Configurações paralelas em ordem aleatória
            val configs = strategies.flatMap { strategy ->
                chunkSizes.flatMap { chunkSize ->
                    threadCounts.map { threads ->
                        Triple(strategy, chunkSize, threads)
                    }
                }
            }.shuffled()

            for ((strategy, chunkSize, threads) in configs) {
                val chunks = createChunks(
                    puzzles = puzzles,
                    chunkSize = chunkSize,
                    strategy = strategy,
                    seed = rep
                )
                val queue = strategy.createQueue(chunks)
                val ms = runParallel(queue, threads, solverType) / 1e6
                out.appendText("$solverType;${strategy.name};$chunkSize;$threads;$rep;$ms\n")
            }
            println("$solverType: repetição $rep/$reps concluída")
        }
    }
}