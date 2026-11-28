"""Correctness tests. Run:  python src/test_correctness.py"""
import random

from agents import AlphaBetaAgent, MCTSAgent, MinimaxAgent, RandomAgent
from connect4 import HEIGHT, H1, WIDTH, WINDOWS, Position, has_won


def random_position(rng, plies):
    pos = Position()
    for _ in range(plies):
        moves = pos.legal_moves()
        if not moves:
            break
        pos = pos.play(rng.choice(moves))
        if pos.last_mover_won():
            return None
    return pos


def test_has_won_matches_windows():
    """Bitboard win test == brute-force check over all 69 windows."""
    rng = random.Random(1)
    for _ in range(20000):
        bb = rng.getrandbits(WIDTH * H1) & sum(
            ((1 << HEIGHT) - 1) << (c * H1) for c in range(WIDTH))
        brute = any(bb & w == w for w in WINDOWS)
        assert has_won(bb) == brute
    print("ok  has_won == brute force on 20000 random boards")


def test_play_and_turns():
    pos = Position()
    for col in (3, 3, 3, 3, 3, 3):
        assert pos.can_play(col) or col == 3
        pos = pos.play(col)
    assert not pos.can_play(3)
    assert pos.moves == 6
    print("ok  column fills after 6 stones")


def test_minimax_equals_alphabeta():
    """Alpha-beta must return exactly the same value and move as minimax."""
    rng = random.Random(7)
    checked = 0
    for plies in (0, 4, 8, 12, 16, 20):
        for _ in range(5):
            pos = random_position(rng, plies)
            if pos is None:
                continue
            for d in (1, 2, 3, 4, 5):
                mm, ab = MinimaxAgent(d), AlphaBetaAgent(d)
                v1, c1 = mm.search(pos)
                v2, c2 = ab.search(pos)
                assert (v1, c1) == (v2, c2), (plies, d, v1, c1, v2, c2)
                assert ab.stats["nodes"] <= mm.stats["nodes"]
                checked += 1
    print(f"ok  minimax == alpha-beta on {checked} (position, depth) pairs")


def test_tactics():
    """Take an immediate win and block an immediate loss."""
    # X has three in the bottom row (cols 0-2); X to move -> must play col 3
    pos = Position()
    for col in (0, 0, 1, 1, 2, 2):        # X:0,1,2 bottom ; O:0,1,2 second row
        pos = pos.play(col)
    for agent in (MinimaxAgent(2), AlphaBetaAgent(2), MCTSAgent(2000, seed=1)):
        assert agent.choose(pos) == 3, agent.name()
    # now O to move with X threatening col 3: play X's threat as O's problem
    pos = Position()
    for col in (0, 6, 1, 6, 2):           # X: 0,1,2 ; O: 6,6 ; O to move
        pos = pos.play(col)
    for agent in (MinimaxAgent(3), AlphaBetaAgent(3), MCTSAgent(3000, seed=1)):
        assert agent.choose(pos) == 3, agent.name()
    print("ok  all agents win-in-1 and block-in-1")


def test_mcts_beats_random():
    rng_wins = 0
    for g in range(10):
        a, b = MCTSAgent(300, seed=g), RandomAgent(seed=g)
        players = (a, b) if g % 2 == 0 else (b, a)
        pos = Position()
        turn = 0
        while True:
            pos = pos.play(players[turn].choose(pos))
            if pos.last_mover_won():
                winner = players[turn]
                break
            if pos.is_full():
                winner = None
                break
            turn ^= 1
        rng_wins += winner is a
    assert rng_wins >= 9, rng_wins
    print(f"ok  MCTS(300) beats Random {rng_wins}/10")


if __name__ == "__main__":
    test_has_won_matches_windows()
    test_play_and_turns()
    test_minimax_equals_alphabeta()
    test_tactics()
    test_mcts_beats_random()
    print("ALL TESTS PASSED")
