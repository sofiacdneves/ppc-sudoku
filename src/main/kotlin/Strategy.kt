import java.util.concurrent.BlockingQueue
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.PriorityBlockingQueue

data class Chunk(val id: Int, val puzzles: List<Puzzle>, val priority: Double)

interface Strategy {
    val name: String
    fun createQueue(chunks: List<Chunk>): BlockingQueue<Chunk>
}

// Fila FIFO: os chunks saem pela ordem em que foram criados.
object Dynamic : Strategy {
    override val name = "dynamic"
    override fun createQueue(chunks: List<Chunk>): BlockingQueue<Chunk> =
        LinkedBlockingQueue<Chunk>().apply { addAll(chunks) }
}

// Prioriza os puzzles mais difíceis.
object DifficultyInformed : Strategy {
    override val name = "difficulty_informed"
    override fun createQueue(chunks: List<Chunk>): BlockingQueue<Chunk> {
        val comparator = compareByDescending<Chunk> { it.priority }.thenBy { it.id }
        return PriorityBlockingQueue(chunks.size.coerceAtLeast(1), comparator).apply { addAll(chunks) }
    }
}
