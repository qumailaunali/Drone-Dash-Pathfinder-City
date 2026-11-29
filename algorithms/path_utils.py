"""Route helpers shared by Simulated Annealing and the Genetic Algorithm.

A route is a list of cells [(row, col), ...] from start to goal where every
step moves to a 4-neighbour that the drone may enter.
SA and GA do NOT use A*: they build routes with random walks and improve them.
"""
from environment.obstacles import move_cost


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def path_cost(grid, path):
    """Same cost model as A*: the cost of every cell entered after the start."""
    return sum(move_cost(grid.get(c)) for c in path[1:])


def is_valid(grid, path, start, goal):
    if not path or path[0] != start or path[-1] != goal:
        return False
    for a, b in zip(path, path[1:]):
        if manhattan(a, b) != 1 or not grid.is_passable(b):
            return False
    return True


def loop_erase(path):
    """Remove loops: if a cell appears twice, cut out everything between."""
    out, pos = [], {}
    for c in path:
        if c in pos:
            k = pos[c]
            for x in out[k + 1:]:
                del pos[x]
            out = out[:k + 1]
        else:
            pos[c] = len(out)
            out.append(c)
    return out


def random_walk(grid, a, b, rng, bias=0.8, max_steps=None):
    """Wander from a to b. With probability `bias` take a step that gets closer
    to b, otherwise a random step. Returns a loop-free route or None."""
    if max_steps is None:
        max_steps = 25 * (grid.rows + grid.cols)
    cur, prev, path = a, None, [a]
    for _ in range(max_steps):
        if cur == b:
            return loop_erase(path)
        nbrs = list(grid.neighbors(cur))
        if not nbrs:
            return None
        if prev in nbrs and len(nbrs) > 1:
            nbrs.remove(prev)                      # don't immediately turn back
        d = manhattan(cur, b)
        closer = [n for n in nbrs if manhattan(n, b) < d]
        nxt = rng.choice(closer) if closer and rng.random() < bias else rng.choice(nbrs)
        prev, cur = cur, nxt
        path.append(cur)
    return loop_erase(path) if cur == b else None


def random_route(grid, start, goal, rng, tries=60):
    """A first, rough route (used to start SA and to fill the GA population)."""
    for _ in range(tries):
        p = random_walk(grid, start, goal, rng, bias=rng.uniform(0.55, 0.9))
        if p:
            return p
    return None


def reroute(grid, path, rng, max_seg=10):
    """Small random change: replace a short piece of the route with a new random piece."""
    if len(path) < 3:
        return path
    i = rng.randrange(0, len(path) - 2)
    j = rng.randrange(i + 2, min(len(path), i + 2 + max_seg))
    a, b = path[i], path[j]
    seg = random_walk(grid, a, b, rng, bias=rng.uniform(0.6, 0.97), max_steps=8 * manhattan(a, b) + 24)
    if seg is None:
        return path
    return loop_erase(path[:i] + seg + path[j + 1:])
