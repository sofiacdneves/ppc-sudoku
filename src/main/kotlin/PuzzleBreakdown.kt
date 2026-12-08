import java.io.File
import kotlin.system.measureNanoTime

class PuzzleBreakdown {
    fun runByCategory(
        puzzles: List<Puzzle>,
        solverType: SolverType,
        reps: Int = 10,
        outFile: File = File("results/raw/puzzle_times.csv")
    ) {
        outFile.parentFile?.mkdirs()
        if (!outFile.exists()) {
            outFile.writeText("solver;repetition;puzzleId;category;ms\n")
        }

        val solver = createSolver(solverType)
        for (rep in 1..reps) {
            for (puzzle in puzzles) {
                val ms = measureNanoTime { solver.solve(puzzle.sudoku) } / 1e6
                outFile.appendText("$solverType;$rep;${puzzle.id};${puzzle.category};$ms\n")
            }
        }
    }
}

fun main() {
    val puzzles = loadBatch(File("data/batch_100.csv"))
    val outFile = File("results/raw/puzzle_times.csv")
    if (outFile.exists()) {
        outFile.delete()
    }

    val breakdown = PuzzleBreakdown()
    for (solverType in SolverType.entries) {
        breakdown.runByCategory(puzzles = puzzles, solverType = solverType, reps = 30, outFile = outFile)
    }

    println("Tempos por puzzle/categoria guardados em ${outFile.path}")
}