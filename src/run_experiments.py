"""Experiments for the Connect 4 agent comparison.

Usage (from the repository root):
    python src/run_experiments.py depth        # Exp A: nodes/time vs depth
    python src/run_experiments.py memory       # Exp B: peak memory
    python src/run_experiments.py mcts         # Exp C: MCTS vs #simulations + move quality
    python src/run_experiments.py quality      # Exp D: move quality of search depth
    python src/run_experiments.py tournament   # Exp E: round-robin games
    python src/run_experiments.py all
Results are written as CSV into results/.  All randomness is seeded.
"""
import csv
import os
import random
import statistics as st
import sys
import time
import tracemalloc
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(__file__))
from agents import (AlphaBetaAgent, MCTSAgent, MinimaxAgent, RandomAgent,  # noqa: E402
                    WIN_SCORE)
from connect4 import NATURAL_ORDER, Position  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
os.makedirs(RES, exist_ok=True)

SEED = 2026
PHASES = {"opening": 6, "middle": 12, "late": 18}   # plies already played
POS_PER_PHASE = 10


def make_positions():
    """30 reproducible non-terminal positions (10 per phase)."""
    rng = random.Random(SEED)
    out = []
    for phase, plies in PHASES.items():
        while sum(1 for p in out if p[0] == phase) < POS_PER_PHASE:
            pos = Position()
            ok = True
            for _ in range(plies):
                moves = pos.legal_moves(NATURAL_ORDER)
                pos = pos.play(rng.choice(moves))
                if pos.last_mover_won():
                    ok = False
                    break
            if ok and not pos.is_full():
                out.append((phase, pos))
    return out


def write_csv(name, rows):
    path = os.path.join(RES, name)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", path)


def timed_search(agent, pos, repeats):
    """Run agent.search `repeats` times; return (stats of the last run, min time)."""
    best_t = float("inf")
    for _ in range(repeats):
        agent.search(pos)
        best_t = min(best_t, agent.stats["time"])
    return agent.stats, best_t


# ---------------------------------------------------------------- Exp A
def exp_depth():
    positions = make_positions()
    configs = [("Minimax", MinimaxAgent, "center", range(1, 8)),
               ("AlphaBeta-natural", AlphaBetaAgent, "natural", range(1, 10)),
               ("AlphaBeta-center", AlphaBetaAgent, "center", range(1, 10))]
    rows = []
    ref = {}      # (pos index, depth) -> (value, col) from minimax for the equality check
    mismatches = 0
    for label, cls, order, depths in configs:
        for d in depths:
            for i, (phase, pos) in enumerate(positions):
                agent = cls(d, ordering=order)
                # time: min of 3 for fast searches, 1 for slow ones
                st0, _ = timed_search(agent, pos, 1)
                repeats = 3 if st0["time"] < 0.3 else 1
                stats, t = timed_search(agent, pos, repeats) if repeats > 1 else (st0, st0["time"])
                value, col = stats["value"], None
                if label == "Minimax":
                    ref[(i, d)] = stats["value"]
                elif (i, d) in ref and ref[(i, d)] != stats["value"]:
                    mismatches += 1
                rows.append({"algorithm": label, "depth": d, "pos": i, "phase": phase,
                             "nodes": stats["nodes"], "time_s": round(t, 6),
                             "value": stats["value"], "max_depth": stats["max_depth"]})
            print(f"[depth] {label} d={d} done", flush=True)
    print("value mismatches vs minimax:", mismatches)
    write_csv("exp_a_depth.csv", rows)
    with open(os.path.join(RES, "exp_a_check.txt"), "w") as f:
        f.write(f"value mismatches between alpha-beta and minimax: {mismatches}\n")


# ---------------------------------------------------------------- Exp B
def exp_memory():
    positions = make_positions()[::6]            # 5 positions
    rows = []
    for label, make in [("Minimax d=5", lambda: MinimaxAgent(5)),
                        ("Minimax d=6", lambda: MinimaxAgent(6)),
                        ("AlphaBeta d=5", lambda: AlphaBetaAgent(5)),
                        ("AlphaBeta d=6", lambda: AlphaBetaAgent(6)),
                        ("AlphaBeta d=8", lambda: AlphaBetaAgent(8)),
                        ("MCTS n=1000", lambda: MCTSAgent(1000, seed=1)),
                        ("MCTS n=5000", lambda: MCTSAgent(5000, seed=1)),
                        ("MCTS n=20000", lambda: MCTSAgent(20000, seed=1))]:
        peaks, nodes = [], []
        for _, pos in positions:
            agent = make()
            tracemalloc.start()
            agent.choose(pos)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            peaks.append(peak / 1024)
            nodes.append(agent.stats["nodes"])
        rows.append({"agent": label, "peak_kib_mean": round(st.mean(peaks), 1),
                     "nodes_mean": round(st.mean(nodes), 1),
                     "stack_or_tree": "tree nodes stored" if label.startswith("MCTS")
                     else "recursion depth only"})
        print("[memory]", rows[-1], flush=True)
    write_csv("exp_b_memory.csv", rows)


# ---------------------------------------------------------------- reference
def root_values(pos, depth):
    """Exact value of each legal root move at `depth` (alpha-beta, full window per move)."""
    vals = {}
    agent = AlphaBetaAgent(depth - 1)
    for col in pos.legal_moves(NATURAL_ORDER):
        child = pos.play(col)
        if child.last_mover_won():
            vals[col] = WIN_SCORE
        elif child.is_full():
            vals[col] = 0
        else:
            v, _ = agent.search(child)
            vals[col] = -v
    return vals


REF_DEPTH = 8


def reference_table(positions):
    return [root_values(pos, REF_DEPTH) for _, pos in positions]


# ---------------------------------------------------------------- Exp C
def exp_mcts():
    positions = make_positions()
    refs = reference_table(positions)
    rows = []
    for n in (100, 300, 1000, 3000, 10000, 30000):
        for i, (phase, pos) in enumerate(positions):
            for seed in range(3):
                agent = MCTSAgent(n, seed=1000 * i + seed)
                col = agent.choose(pos)
                best = max(refs[i].values())
                rows.append({"simulations": n, "pos": i, "phase": phase, "seed": seed,
                             "time_s": round(agent.stats["time"], 6),
                             "tree_nodes": agent.stats["nodes"],
                             "optimal": int(refs[i][col] == best),
                             "regret_rank": sorted(refs[i].values(), reverse=True)
                             .index(refs[i][col])})
        print(f"[mcts] n={n} done", flush=True)
    write_csv("exp_c_mcts.csv", rows)


# ---------------------------------------------------------------- Exp D
def exp_quality():
    positions = make_positions()
    refs = reference_table(positions)
    rows = []
    for d in range(1, 8):
        for i, (phase, pos) in enumerate(positions):
            agent = AlphaBetaAgent(d)
            col = agent.choose(pos)
            best = max(refs[i].values())
            rows.append({"depth": d, "pos": i, "phase": phase,
                         "optimal": int(refs[i][col] == best),
                         "regret_rank": sorted(refs[i].values(), reverse=True)
                         .index(refs[i][col])})
        print(f"[quality] d={d} done", flush=True)
    write_csv("exp_d_quality.csv", rows)


# ---------------------------------------------------------------- Exp E
CONTENDERS = [("AB d=2", lambda s: AlphaBetaAgent(2)),
              ("AB d=4", lambda s: AlphaBetaAgent(4)),
              ("AB d=6", lambda s: AlphaBetaAgent(6)),
              ("MCTS n=500", lambda s: MCTSAgent(500, seed=s)),
              ("MCTS n=2000", lambda s: MCTSAgent(2000, seed=s)),
              ("MCTS n=8000", lambda s: MCTSAgent(8000, seed=s))]
N_OPENINGS = 16


def play_game(args):
    """Return (winner_index or None, move_times per player, plies)."""
    ia, ib, opening, a_first, seed = args
    agents = [CONTENDERS[ia][1](seed), CONTENDERS[ib][1](seed + 1)]
    order = [0, 1] if a_first else [1, 0]
    pos = Position()
    for col in opening:                       # same random opening for both sides
        pos = pos.play(col)
    turn = 0
    times = [[], []]
    plies = len(opening)
    while True:
        who = order[turn]
        t0 = time.perf_counter()
        col = agents[who].choose(pos)
        times[who].append(time.perf_counter() - t0)
        pos = pos.play(col)
        plies += 1
        if pos.last_mover_won():
            return ia, ib, who, times, plies
        if pos.is_full():
            return ia, ib, None, times, plies
        turn ^= 1


def exp_tournament():
    rng = random.Random(SEED + 5)
    openings = []
    while len(openings) < N_OPENINGS:          # 4 random plies, non-terminal
        pos, moves = Position(), []
        for _ in range(4):
            c = rng.choice(pos.legal_moves(NATURAL_ORDER))
            moves.append(c)
            pos = pos.play(c)
        openings.append(tuple(moves))
    jobs = []
    for ia in range(len(CONTENDERS)):
        for ib in range(ia + 1, len(CONTENDERS)):
            for k, op in enumerate(openings):
                for a_first in (True, False):
                    jobs.append((ia, ib, op, a_first, 10_000 + k))
    print(f"[tournament] {len(jobs)} games", flush=True)
    rows = []
    with Pool(2) as pool:
        for n, (ia, ib, who, times, plies) in enumerate(pool.imap_unordered(play_game, jobs, chunksize=4), 1):
            rows.append({"a": CONTENDERS[ia][0], "b": CONTENDERS[ib][0],
                         "winner": "draw" if who is None else CONTENDERS[(ia, ib)[who]][0],
                         "plies": plies,
                         "a_ms_per_move": round(1000 * st.mean(times[0]), 3) if times[0] else 0,
                         "b_ms_per_move": round(1000 * st.mean(times[1]), 3) if times[1] else 0})
            if n % 50 == 0:
                print(f"[tournament] {n}/{len(jobs)}", flush=True)
    write_csv("exp_e_tournament.csv", rows)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    table = {"depth": exp_depth, "memory": exp_memory, "mcts": exp_mcts,
             "quality": exp_quality, "tournament": exp_tournament}
    for name in (table if which == "all" else [which]):
        t0 = time.time()
        table[name]()
        print(f"== {name} finished in {time.time() - t0:.1f}s", flush=True)
