
import java.util.concurrent.BlockingQueue
import java.util.concurrent.Executors
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.Callable
import kotlin.random.Random
import kotlin.system.measureNanoTime

fun createChunks(puzzles: List<Puzzle>, chunkSize: Int, seed: Int = 7): List<Chunk> {
    require(chunkSize > 0) { "O tamanho do chunk tem de ser positivo." }
    return puzzles.shuffled(Random(seed))
        .chunked(chunkSize)
        .mapIndexed { index, ps -> Chunk(index, ps, ps.map { it.category.ordinal }.average()) }
}

fun runParallel(queue: BlockingQueue<Chunk>, nThreads: Int, solverType: SolverType): Long {
    val executor = Executors.newFixedThreadPool(nThreads)
    val elapsed = measureNanoTime {
        try {
            val workers = (1..nThreads).map {
                executor.submit(Callable {
                    val solver = createSolver(solverType)
                    while (true) {
                        val chunk = queue.poll() ?: break
                        chunk.puzzles.forEach { solver.solve(it.sudoku) }
                    }
                })
            }
            workers.forEach { it.get() }
        } finally {
            executor.shutdown()
        }
    }
    return elapsed
}
