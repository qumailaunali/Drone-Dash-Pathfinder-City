"""All path-finding algorithms in one place (used by the game and the Battle mode)."""
from algorithms.astar import AStar
from algorithms.simulated_annealing import SimulatedAnnealing
from algorithms.genetic_algorithm import GeneticAlgorithm

ALGORITHMS = {"A*": AStar, "SA": SimulatedAnnealing, "GA": GeneticAlgorithm}
ORDER = ["A*", "SA", "GA"]


def make(short, grid, start, goal):
    return ALGORITHMS[short](grid, start, goal)
