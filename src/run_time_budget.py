"""Run paired Alpha-Beta vs MCTS games with a shared per-move wall-clock budget."""

import argparse
import csv
import math
import random
import statistics
import time
from pathlib import Path

from agents import AlphaBetaAgent, MCTSAgent, WIN_SCORE
from connect4 import CENTER_ORDER, NATURAL_ORDER, Position


class SearchExpired(Exception):
    pass


class TimedAlphaBeta(AlphaBetaAgent):
    def _negamax(self, pos, depth, alpha, beta, ply):
        if time.perf_counter() >= self.deadline:
            raise SearchExpired
        return super()._negamax(pos, depth, alpha, beta, ply)

    def choose(self, pos, *, deadline):
        self.deadline = deadline
        move = pos.legal_moves(CENTER_ORDER)[0]
        remaining = 42 - pos.mask.bit_count()
        for self.depth in range(1, remaining + 1):
            if time.perf_counter() >= deadline:
                break
            try:
                value, candidate = self.search(pos)
            except SearchExpired:
                break
            if time.perf_counter() >= deadline:
                break
            move = candidate
            if abs(value) >= WIN_SCORE - 42:
                break
        return move


def opening_positions(count, seed):
    rng = random.Random(seed)
    openings = set()
    while len(openings) < count:
        pos = Position()
        moves = []
        for _ in range(4):
            col = rng.choice(pos.legal_moves(NATURAL_ORDER))
            moves.append(col)
            pos = pos.play(col)
        opening = tuple(moves)
        if opening not in openings:
            openings.add(opening)
            yield opening, pos


def play_game(pos, opening, first, seed, budget):
    agents = {"Alpha-Beta": TimedAlphaBeta(1), "MCTS": MCTSAgent(0, seed=seed)}
    second = "MCTS" if first == "Alpha-Beta" else "Alpha-Beta"
    times = {name: [] for name in agents}
    player, other = first, second
    while True:
        start = time.perf_counter()
        col = agents[player].choose(pos, deadline=start + budget)
        times[player].append(time.perf_counter() - start)
        pos = pos.play(col)
        if pos.last_mover_won():
            winner = player
            break
        if pos.is_full():
            winner = "draw"
            break
        player, other = other, player
    row = {
        "opening": " ".join(map(str, opening)),
        "first": first,
        "mcts_seed": seed,
        "budget_ms": budget * 1_000,
        "winner": winner,
    }
    for name, prefix in (("Alpha-Beta", "ab"), ("MCTS", "mcts")):
        durations = times[name]
        row[f"{prefix}_moves"] = len(durations)
        row[f"{prefix}_mean_ms"] = statistics.mean(durations) * 1_000
        row[f"{prefix}_max_ms"] = max(durations) * 1_000
        row[f"{prefix}_over_budget"] = sum(duration > budget for duration in durations)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget-ms", type=float, default=100)
    parser.add_argument("--openings", type=int, default=8)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if not math.isfinite(args.budget_ms) or args.budget_ms <= 0:
        parser.error("--budget-ms must be positive and finite")
    if not 1 <= args.openings <= 7**4:
        parser.error("--openings must be between 1 and 2401")
    rows = []
    for index, (opening, pos) in enumerate(opening_positions(args.openings, args.seed)):
        for first in ("Alpha-Beta", "MCTS"):
            row = play_game(pos, opening, first, args.seed + index, args.budget_ms / 1_000)
            rows.append(row)
            print(f"Game {len(rows)}/{2 * args.openings}: {row['winner']}", flush=True)
    with args.output.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
