import java.util.concurrent.BlockingQueue
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.PriorityBlockingQueue
import kotlin.random.Random

data class Chunk(val id: Int, val puzzles: List<Puzzle>, val priority: Double)

interface Strategy {
    val name: String
    fun orderPuzzles(puzzles: List<Puzzle>, seed: Int): List<Puzzle>
    fun createQueue(chunks: List<Chunk>): BlockingQueue<Chunk>
}

// FIFO: os workers retiram os chunks pela ordem da fila.
// A lista de puzzles é previamente baralhada.
object Dynamic : Strategy {
    override val name = "dynamic"

    override fun orderPuzzles(puzzles: List<Puzzle>, seed: Int): List<Puzzle> {
        return puzzles.shuffled(Random(seed))
    }
    override fun createQueue(chunks: List<Chunk>): BlockingQueue<Chunk> {
        return LinkedBlockingQueue<Chunk>().apply {
            addAll(chunks)
        }
    }
}

// Prioriza os chunks com maior dificuldade.
object DifficultyInformed : Strategy {
    override val name = "difficulty_informed"

    override fun orderPuzzles(puzzles: List<Puzzle>, seed: Int): List<Puzzle> {
        return puzzles.sortedWith(
            compareByDescending<Puzzle> { it.category.ordinal }.thenBy { it.id }
        )
    }
    override fun createQueue(chunks: List<Chunk>): BlockingQueue<Chunk> {
        val comparator = compareByDescending<Chunk> { it.priority }.thenBy { it.id }
        return PriorityBlockingQueue(chunks.size.coerceAtLeast(1), comparator
        ).apply { addAll(chunks) }
    }
}

// Prioriza os chunks com maior dificuldade.
object DifficultyInformedAsc : Strategy {
    override val name = "difficulty_informed_asc"

    override fun orderPuzzles(puzzles: List<Puzzle>, seed: Int): List<Puzzle> {
        return puzzles.sortedWith(
            compareBy<Puzzle> { it.category.ordinal }.thenBy { it.id }
        )
    }
    override fun createQueue(chunks: List<Chunk>): BlockingQueue<Chunk> {
        val comparator = compareBy<Chunk> { it.priority }.thenBy { it.id }
        return PriorityBlockingQueue(chunks.size.coerceAtLeast(1), comparator
        ).apply { addAll(chunks) }
    }
}
