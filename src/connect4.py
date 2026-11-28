"""Connect 4 (7 columns x 6 rows) on bitboards.

Bit layout: each column uses 7 bits (6 cells + 1 sentinel bit on top),
bit index = col * 7 + row, row 0 is the bottom.
`mine` holds the stones of the player to move, `mask` holds all stones.
"""

WIDTH, HEIGHT = 7, 6
H1 = HEIGHT + 1
# column order used for move ordering (center first)
CENTER_ORDER = (3, 2, 4, 1, 5, 0, 6)
NATURAL_ORDER = (0, 1, 2, 3, 4, 5, 6)

BOTTOM = sum(1 << (c * H1) for c in range(WIDTH))
BOARD_MASK = BOTTOM * ((1 << HEIGHT) - 1)


def _build_windows():
    """All 69 winning lines of length 4 as bit masks."""
    wins = []
    dirs = ((1, 0), (0, 1), (1, 1), (1, -1))  # (dcol, drow)
    for c in range(WIDTH):
        for r in range(HEIGHT):
            for dc, dr in dirs:
                cells = [(c + k * dc, r + k * dr) for k in range(4)]
                if all(0 <= cc < WIDTH and 0 <= rr < HEIGHT for cc, rr in cells):
                    wins.append(sum(1 << (cc * H1 + rr) for cc, rr in cells))
    return tuple(wins)


WINDOWS = _build_windows()
assert len(WINDOWS) == 69


def has_won(bb: int) -> bool:
    """True if bitboard `bb` contains four in a row."""
    m = bb & (bb >> H1)            # horizontal
    if m & (m >> (2 * H1)):
        return True
    m = bb & (bb >> HEIGHT)        # diagonal \
    if m & (m >> (2 * HEIGHT)):
        return True
    m = bb & (bb >> (HEIGHT + 2))  # diagonal /
    if m & (m >> (2 * (HEIGHT + 2))):
        return True
    m = bb & (bb >> 1)             # vertical
    return bool(m & (m >> 2))


class Position:
    """Immutable-ish position; `play` returns a new Position."""

    __slots__ = ("mine", "mask", "moves")

    def __init__(self, mine: int = 0, mask: int = 0, moves: int = 0):
        self.mine = mine      # stones of the player to move
        self.mask = mask      # all stones
        self.moves = moves    # number of stones played

    def can_play(self, col: int) -> bool:
        return (self.mask & (1 << (col * H1 + HEIGHT - 1))) == 0

    def legal_moves(self, order=CENTER_ORDER):
        return [c for c in order if self.can_play(c)]

    def play(self, col: int) -> "Position":
        """Drop a stone in `col` for the player to move; turn passes."""
        new_mask = self.mask | (self.mask + (1 << (col * H1)))
        opp = self.mine ^ self.mask          # stones of the opponent
        return Position(opp, new_mask, self.moves + 1)

    def last_mover_won(self) -> bool:
        """After `play`, the mover is `mine ^ mask`: did they just win?"""
        return has_won(self.mine ^ self.mask)

    def is_full(self) -> bool:
        return self.moves == WIDTH * HEIGHT

    def key(self):
        return (self.mine, self.mask)

    def __str__(self):
        # X = player who moved first, O = second
        first_is_mine = self.moves % 2 == 0
        mine_ch, opp_ch = ("X", "O") if first_is_mine else ("O", "X")
        rows = []
        for r in range(HEIGHT - 1, -1, -1):
            line = []
            for c in range(WIDTH):
                bit = 1 << (c * H1 + r)
                if self.mine & bit:
                    line.append(mine_ch)
                elif self.mask & bit:
                    line.append(opp_ch)
                else:
                    line.append(".")
            rows.append(" ".join(line))
        return "\n".join(rows)
