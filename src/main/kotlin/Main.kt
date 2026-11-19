import java.io.File
import kotlin.system.measureNanoTime

fun runSequential(puzzles: List<Puzzle>, solverType: SolverType): Long {
    val solver = createSolver(solverType)
    return measureNanoTime { puzzles.forEach { solver.solve(it.sudoku) } }
}

fun main() {
    val puzzles = prepareBatch(File("data/batch_500.csv"), perCategory = 125)

    val repetitions = mapOf(SolverType.SAT to 30, SolverType.BRUTE_FORCE to 5)
    val strategies = listOf(Dynamic, DifficultyInformed)
    val chunkSizes = listOf(1, 4, 16)
    val threadCounts = listOf(1, 2, 4, 8, 12)

    val out = File("results/benchmark.csv")
    out.parentFile.mkdirs()
    if (!out.exists()) out.writeText("solver;strategy;chunkSize;threads;repetition;ms\n")

    for ((solverType, reps) in repetitions) {
        // aquecimento da JVM (descartado)
        puzzles.take(40).forEach { createSolver(solverType).solve(it.sudoku) }

        for (rep in 1..reps) {
            // base do speedup: tudo numa só thread, sem pool
            val seqMs = runSequential(puzzles, solverType) / 1e6
            out.appendText("$solverType;sequential;0;1;$rep;$seqMs\n")

            // as configurações, por ordem aleatória
            val configs = strategies.flatMap { s ->
                chunkSizes.flatMap { c -> threadCounts.map { t -> Triple(s, c, t) } }
            }.shuffled()

            for ((strategy, chunkSize, threads) in configs) {
                val chunks = createChunks(puzzles, chunkSize, seed = rep)
                val queue = strategy.createQueue(chunks)      // fila nova em cada corrida
                val ms = runParallel(queue, threads, solverType) / 1e6
                out.appendText("$solverType;${strategy.name};$chunkSize;$threads;$rep;$ms\n")
            }
            println("$solverType: repetição $rep/$reps feita")
        }
    }
}