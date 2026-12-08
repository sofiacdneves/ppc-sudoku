import java.util.concurrent.BlockingQueue
import java.util.concurrent.Callable
import java.util.concurrent.Executors
import java.util.concurrent.Semaphore
import kotlin.system.measureNanoTime

fun createChunks(puzzles: List<Puzzle>, chunkSize: Int, strategy: Strategy, seed: Int = 7): List<Chunk> {
    require(chunkSize > 0) { "O tamanho do chunk tem de ser positivo." }
    val orderedPuzzles = strategy.orderPuzzles(puzzles, seed)
    return orderedPuzzles.chunked(chunkSize)
        .mapIndexed { index, puzzlesInChunk ->
            val priority = puzzlesInChunk
                .map { it.category.ordinal }
                .average()
            Chunk(id = index, puzzles = puzzlesInChunk, priority = priority)
        }
}

fun runParallel(queue: BlockingQueue<Chunk>, nThreads: Int, solverType: SolverType): Long {
    require(nThreads > 0) { "O número de threads tem de ser positivo." }

    val executor = Executors.newFixedThreadPool(nThreads)
    val readySem = Semaphore(0)
    val startSem = Semaphore(0)

    try {
        val workers = (1..nThreads).map {
            executor.submit(Callable {
                // Inicializa o solver fora da medição de tempo
                val solver = createSolver(solverType)
                readySem.release()
                startSem.acquire()

                while (true) {
                    val chunk = queue.poll() ?: break
                    chunk.puzzles.forEach { puzzle -> solver.solve(puzzle.sudoku) }
                }
            })
        }

        // Aguarda que todas as threads criem o seu solver
        readySem.acquire(nThreads)
        val elapsed = measureNanoTime {
            // Liberta todas as threads em simultâneo
            startSem.release(nThreads)
            workers.forEach { it.get() }
        }
        return elapsed
    } finally {
        executor.shutdown()
    }
}