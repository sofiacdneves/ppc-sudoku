import io.github.ilikeyourhat.kudoku.generating.defaultGenerator
import io.github.ilikeyourhat.kudoku.model.Sudoku
import io.github.ilikeyourhat.kudoku.parsing.fromSingleLineString
import io.github.ilikeyourhat.kudoku.rating.Difficulty
import io.github.ilikeyourhat.kudoku.type.Classic9x9
import java.io.File
import java.util.concurrent.Callable
import java.util.concurrent.Executors
import io.github.ilikeyourhat.kudoku.parsing.toSingleLineString


data class Puzzle(val id: Int, val category: Difficulty, val sudoku: Sudoku)
private val CATEGORIES = listOf(Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD, Difficulty.VERY_HARD)

// Gera o puzzle número [id] do lote.
fun generatePuzzle(id: Int, perCategory: Int): Puzzle {
    val category = CATEGORIES[id / perCategory]
    val generator = Sudoku.defaultGenerator()
    return Puzzle(id, category, generator.generate(Classic9x9, category))
}

// Gera o lote completo em paralelo, com um pool fixo de threads.
fun generateBatchParallel(perCategory: Int, nThreads: Int = Runtime.getRuntime().availableProcessors()): List<Puzzle> {
    val total = perCategory * CATEGORIES.size
    val pool = Executors.newFixedThreadPool(nThreads)
    try {
        val futures = (total - 1 downTo 0).map { id ->
            pool.submit(Callable { generatePuzzle(id, perCategory) })
        }
        return futures.map { it.get() }.sortedBy { it.id }
    } finally {
        pool.shutdown()
    }
}

fun saveBatch(batch: List<Puzzle>, file: File) {
    file.parentFile?.mkdirs()
    file.writeText(batch.joinToString("\n") { "${it.category};${it.sudoku.toSingleLineString()}" })
}

//lê o batch salvo
fun loadBatch(file: File): List<Puzzle> =
    file.readLines().filter { it.isNotBlank() }.mapIndexed { i, line ->
        val (category, text) = line.split(";")
        Puzzle(i, Difficulty.valueOf(category.uppercase()), Sudoku.fromSingleLineString(text))
    }

fun prepareBatch(file: File, perCategory: Int): List<Puzzle> {
    if (file.exists()) return loadBatch(file)
    val batch = generateBatchParallel(perCategory)
    saveBatch(batch, file)
    return batch
}