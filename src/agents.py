"""Three game-playing agents for Connect 4.

* MinimaxAgent    - depth-limited minimax (negamax form), no pruning
* AlphaBetaAgent  - same search + alpha-beta pruning (optional move ordering)
* MCTSAgent       - Monte Carlo Tree Search with UCT and random rollouts

All agents implement `choose(pos) -> column` and expose the statistics of the
last call in `self.stats` (dict).  Search code of Minimax and AlphaBeta is
intentionally identical except for the pruning lines, so the measured
difference comes from pruning only.
"""

import math
import random
import time

from connect4 import (CENTER_ORDER, NATURAL_ORDER, WINDOWS, Position, has_won)

WIN_SCORE = 1_000_000
INF = 10 ** 9


def evaluate(pos: Position) -> int:
    """Heuristic value for the player to move (higher is better).

    For every one of the 69 four-cell windows that holds stones of only one
    player: 1 stone -> 1 point, 2 stones -> 4, 3 stones -> 20 (+ center bonus).
    """
    mine, opp = pos.mine, pos.mine ^ pos.mask
    score = 0
    table = (0, 1, 4, 20, 0)
    for w in WINDOWS:
        a = (mine & w).bit_count()
        b = (opp & w).bit_count()
        if b == 0:
            score += table[a]
        elif a == 0:
            score -= table[b]
    # center column bonus
    center = 0b0111111 << 21
    score += 3 * ((mine & center).bit_count() - (opp & center).bit_count())
    return score


# --------------------------------------------------------------------------
# Minimax / Alpha-Beta (negamax formulation: value for the player to move)
# --------------------------------------------------------------------------
class _SearchAgent:
    prune = False

    def __init__(self, depth: int, ordering: str = "center"):
        self.depth = depth
        self.order = CENTER_ORDER if ordering == "center" else NATURAL_ORDER
        self.stats = {}
        self.nodes = 0
        self.max_depth_seen = 0

    def name(self):
        return f"{type(self).__name__.replace('Agent', '')}(d={self.depth})"

    def _negamax(self, pos: Position, depth: int, alpha: int, beta: int, ply: int) -> int:
        self.nodes += 1
        if ply > self.max_depth_seen:
            self.max_depth_seen = ply
        if pos.is_full():
            return 0
        if depth == 0:
            return evaluate(pos)
        best = -INF
        for col in pos.legal_moves(self.order):
            child = pos.play(col)
            if child.last_mover_won():
                val = WIN_SCORE - ply            # win now, earlier is better
            else:
                val = -self._negamax(child, depth - 1, -beta, -alpha, ply + 1)
            if val > best:
                best = val
            if self.prune:
                if val > alpha:
                    alpha = val
                if alpha >= beta:
                    break
        return best

    def search(self, pos: Position):
        """Return (best_value, best_column) and fill self.stats."""
        self.nodes = 0
        self.max_depth_seen = 0
        t0 = time.perf_counter()
        alpha, beta = -INF, INF
        best_val, best_col = -INF, None
        for col in pos.legal_moves(self.order):
            child = pos.play(col)
            if child.last_mover_won():
                val = WIN_SCORE
            else:
                val = -self._negamax(child, self.depth - 1, -beta, -alpha, 1)
            if val > best_val:
                best_val, best_col = val, col
            if self.prune and val > alpha:
                alpha = val
        dt = time.perf_counter() - t0
        self.stats = {"nodes": self.nodes, "time": dt,
                      "max_depth": self.max_depth_seen, "value": best_val}
        return best_val, best_col

    def choose(self, pos: Position) -> int:
        return self.search(pos)[1]


class MinimaxAgent(_SearchAgent):
    prune = False


class AlphaBetaAgent(_SearchAgent):
    prune = True


# --------------------------------------------------------------------------
# Monte Carlo Tree Search (UCT)
# --------------------------------------------------------------------------
class _Node:
    __slots__ = ("pos", "parent", "col", "children", "untried",
                 "visits", "wins", "terminal")

    def __init__(self, pos, parent, col, terminal):
        self.pos = pos
        self.parent = parent
        self.col = col                    # move that led here
        self.children = []
        self.terminal = terminal          # None | 'win' (prev mover won) | 'draw'
        self.untried = [] if terminal else pos.legal_moves(NATURAL_ORDER)
        self.visits = 0
        self.wins = 0.0                   # score from view of player who moved INTO this node


class MCTSAgent:
    def __init__(self, simulations: int, c: float = 1.41, seed=None):
        self.simulations = simulations
        self.c = c
        self.rng = random.Random(seed)
        self.stats = {}

    def name(self):
        return f"MCTS(n={self.simulations})"

    @staticmethod
    def _terminal_state(pos: Position):
        if pos.last_mover_won():
            return "win"
        if pos.is_full():
            return "draw"
        return None

    def _rollout(self, pos: Position):
        """Random playout. Return 1.0 if the player who moved INTO `pos`
        wins, 0.5 draw, 0.0 loss."""
        rng = self.rng
        mover_is_root_side = True          # True: player who moved into pos
        while True:
            moves = pos.legal_moves(NATURAL_ORDER)
            if not moves:
                return 0.5
            pos = pos.play(rng.choice(moves))
            mover_is_root_side = not mover_is_root_side
            if pos.last_mover_won():
                # the player who just moved won; he is "root side" if flag True
                return 1.0 if mover_is_root_side else 0.0

    def choose(self, pos: Position, *, deadline=None) -> int:
        """Choose using the simulation count, or start rollouts until the deadline."""
        t0 = time.perf_counter()
        root = _Node(pos, None, None, None)
        nodes = 1
        iterations = (range(self.simulations) if deadline is None
                      else iter(lambda: time.perf_counter() < deadline, False))
        completed = 0
        for completed, _ in enumerate(iterations, 1):
            node = root
            # 1. selection
            while not node.untried and node.children:
                log_n = math.log(node.visits)
                node = max(node.children,
                           key=lambda ch: ch.wins / ch.visits
                           + self.c * math.sqrt(log_n / ch.visits))
            # 2. expansion
            if node.untried:
                col = node.untried.pop(self.rng.randrange(len(node.untried)))
                child_pos = node.pos.play(col)
                child = _Node(child_pos, node, col, self._terminal_state(child_pos))
                node.children.append(child)
                node = child
                nodes += 1
            # 3. simulation (result for player who moved into `node`)
            if node.terminal == "win":
                result = 1.0
            elif node.terminal == "draw":
                result = 0.5
            else:
                # rollout returns result for player who moved into node.pos
                result = self._rollout(node.pos)
            # 4. backpropagation (alternate perspective each level)
            while node is not None:
                node.visits += 1
                node.wins += result
                result = 1.0 - result
                node = node.parent
        if deadline is not None and not root.children:
            self.stats = {"nodes": nodes, "time": time.perf_counter() - t0,
                          "simulations": 0, "best_winrate": None}
            return next(iter(pos.legal_moves(CENTER_ORDER)))
        best = max(root.children, key=lambda ch: ch.visits)
        self.stats = {"nodes": nodes, "time": time.perf_counter() - t0,
                      "simulations": completed,
                      "best_winrate": best.wins / best.visits}
        return best.col


class RandomAgent:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.stats = {}

    def name(self):
        return "Random"

    def choose(self, pos: Position) -> int:
        return self.rng.choice(pos.legal_moves(NATURAL_ORDER))
