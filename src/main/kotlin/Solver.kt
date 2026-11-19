import io.github.ilikeyourhat.kudoku.solving.SudokuSolver
import io.github.ilikeyourhat.kudoku.solving.bruteforce.BruteForceSolver
import io.github.ilikeyourhat.kudoku.solving.sat.SatSolver

enum class SolverType { BRUTE_FORCE, SAT }

fun createSolver(type: SolverType): SudokuSolver = when (type) {
    SolverType.BRUTE_FORCE -> BruteForceSolver()
    SolverType.SAT -> SatSolver()
}