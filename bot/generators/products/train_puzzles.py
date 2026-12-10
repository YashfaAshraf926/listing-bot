"""Christmas Train Activity Book puzzles: deterministic word searches (the same grid every build, so the answer key
always matches the page)."""
from __future__ import annotations

import random
import string
from dataclasses import dataclass

ACROSS_DOWN = ((0, 1), (1, 0))                                       # K-1: left to right, top to bottom
ALL_FORWARD = ((0, 1), (1, 0), (1, 1), (-1, 1))                      # 2-3: plus both forward diagonals


@dataclass(frozen=True)
class Placed:
    word: str
    row: int
    col: int
    dr: int
    dc: int

    def cells(self) -> list[tuple[int, int]]:
        return [(self.row + i * self.dr, self.col + i * self.dc) for i in range(len(self.word))]


@dataclass(frozen=True)
class WordSearch:
    grid: tuple[tuple[str, ...], ...]
    placed: tuple[Placed, ...]


def word_search(words: tuple[str, ...], size: int, directions=ACROSS_DOWN, seed: int = 7,
                tries: int = 400) -> WordSearch:
    """Place every word (spaces removed) in a size x size grid; fill the rest with random capitals. Raises if a word
    cannot be placed after `tries` full attempts."""
    clean = [w.replace(" ", "").upper() for w in words]
    if any(len(w) > size for w in clean):
        raise ValueError(f"A word is longer than the {size} x {size} grid.")
    rng = random.Random(seed)
    for _ in range(tries):
        grid: list[list[str | None]] = [[None] * size for _ in range(size)]
        placed: list[Placed] = []
        for word in sorted(clean, key=len, reverse=True):
            spots = []
            for dr, dc in directions:
                for r in range(size):
                    for c in range(size):
                        p = Placed(word, r, c, dr, dc)
                        cells = p.cells()
                        if all(0 <= y < size and 0 <= x < size and grid[y][x] in (None, ch)
                               for (y, x), ch in zip(cells, word)):
                            spots.append(p)
            if not spots:
                break
            p = rng.choice(spots)
            for (y, x), ch in zip(p.cells(), word):
                grid[y][x] = ch
            placed.append(p)
        else:
            letters = string.ascii_uppercase
            full = tuple(tuple(ch or rng.choice(letters) for ch in row) for row in grid)
            order = {w: i for i, w in enumerate(clean)}
            return WordSearch(full, tuple(sorted(placed, key=lambda p: order[p.word])))
    raise ValueError("Could not place every word: use a bigger grid or fewer words.")


# --- crossword --------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Entry:
    number: int
    word: str
    row: int
    col: int
    across: bool

    def cells(self) -> list[tuple[int, int]]:
        return [(self.row, self.col + i) if self.across else (self.row + i, self.col) for i in range(len(self.word))]


@dataclass(frozen=True)
class Crossword:
    rows: int
    cols: int
    entries: tuple[Entry, ...]

    def letters(self) -> dict[tuple[int, int], str]:
        return {cell: ch for e in self.entries for cell, ch in zip(e.cells(), e.word)}


def crossword(words: tuple[str, ...], seed: int = 3, tries: int = 300) -> Crossword:
    """A connected crossword of all `words`: each new word crosses a placed letter, never touches another word side
    by side, and never runs into one end to end. Deterministic for a seed; numbered in reading order."""
    rng = random.Random(seed)
    words = tuple(w.upper() for w in words)
    best = None
    for _ in range(tries):
        order = sorted(words, key=len, reverse=True)
        rest = order[1:]
        rng.shuffle(rest)
        grid: dict[tuple[int, int], str] = {}
        placed: list[tuple[str, int, int, bool]] = []

        def fits(word: str, r: int, c: int, across: bool) -> bool:
            dr, dc = (0, 1) if across else (1, 0)
            if (r - dr, c - dc) in grid or (r + dr * len(word), c + dc * len(word)) in grid:
                return False
            cross = 0
            for i, ch in enumerate(word):
                y, x = r + dr * i, c + dc * i
                if (y, x) in grid:
                    if grid[(y, x)] != ch:
                        return False
                    cross += 1
                    continue
                side = ((y + dc, x + dr), (y - dc, x - dr))          # neighbours across the word's direction
                if any(s in grid for s in side):
                    return False
            return cross > 0

        def put(word: str, r: int, c: int, across: bool) -> None:
            for i, ch in enumerate(word):
                grid[(r, c + i) if across else (r + i, c)] = ch
            placed.append((word, r, c, across))

        put(order[0], 0, 0, True)
        for word in rest:
            spots = []
            for (y, x), ch in list(grid.items()):
                for i, wc in enumerate(word):
                    if wc != ch:
                        continue
                    for across in (True, False):
                        r, c = (y, x - i) if across else (y - i, x)
                        if fits(word, r, c, across):
                            spots.append((r, c, across))
            if not spots:
                break
            put(word, *rng.choice(spots))
        else:
            ys = [y for y, _ in grid]
            xs = [x for _, x in grid]
            h, w = max(ys) - min(ys) + 1, max(xs) - min(xs) + 1
            score = max(h, w) * 10 + abs(h - w)
            if best is None or score < best[0]:
                best = (score, placed[:], min(ys), min(xs), h, w)
    if best is None:
        raise ValueError("Could not build a crossword with these words.")
    _score, placed, y0, x0, h, w = best
    starts = sorted({(r - y0, c - x0) for _w, r, c, _a in placed})
    number = {cell: i + 1 for i, cell in enumerate(starts)}
    entries = sorted((Entry(number[(r - y0, c - x0)], word, r - y0, c - x0, across) for word, r, c, across in placed),
                     key=lambda e: (e.number, not e.across))
    return Crossword(h, w, tuple(entries))


# --- maze -------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Maze:
    rows: int
    cols: int
    walls: frozenset            # open passages are absent: a wall is ((r, c), (r2, c2)) between two cells, sorted
    path: tuple[tuple[int, int], ...]   # the solution from (0, 0) to (rows - 1, cols - 1)


def maze(rows: int, cols: int, seed: int = 5) -> Maze:
    """A perfect maze (one path between any two cells) by depth-first carving, with its solution path."""
    rng = random.Random(seed)
    walls = set()
    for r in range(rows):
        for c in range(cols):
            if c + 1 < cols:
                walls.add(((r, c), (r, c + 1)))
            if r + 1 < rows:
                walls.add(((r, c), (r + 1, c)))
    seen, stack = {(0, 0)}, [(0, 0)]
    while stack:
        r, c = stack[-1]
        nbrs = [(r + dr, c + dc) for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0))
                if 0 <= r + dr < rows and 0 <= c + dc < cols and (r + dr, c + dc) not in seen]
        if not nbrs:
            stack.pop()
            continue
        n = rng.choice(nbrs)
        walls.discard(tuple(sorted(((r, c), n))))
        seen.add(n)
        stack.append(n)
    prev = {(0, 0): None}
    queue = [(0, 0)]
    for cell in queue:
        r, c = cell
        for n in ((r, c + 1), (r + 1, c), (r, c - 1), (r - 1, c)):
            if 0 <= n[0] < rows and 0 <= n[1] < cols and n not in prev and tuple(sorted((cell, n))) not in walls:
                prev[n] = cell
                queue.append(n)
    path, cell = [], (rows - 1, cols - 1)
    while cell is not None:
        path.append(cell)
        cell = prev[cell]
    return Maze(rows, cols, frozenset(walls), tuple(reversed(path)))


# --- small helpers ----------------------------------------------------------------------------------------------
def scramble(word: str, seed: int) -> str:
    """The word's letters shuffled (never the word itself, never starting with its first letter when avoidable)."""
    rng = random.Random(f"{seed}-{word}")
    letters = list(word)
    for _ in range(200):
        rng.shuffle(letters)
        s = "".join(letters)
        if s != word and (s[0] != word[0] or len(set(word)) == 1):
            return s
    return word[::-1]


def missing_numbers(total: int, count: int, seed: int = 4) -> tuple[int, ...]:
    """Which numbers of 1..total are left blank on the number train (never the first one)."""
    rng = random.Random(seed)
    return tuple(sorted(rng.sample(range(2, total + 1), count)))


def sums(count: int, limit: int, seed: int, subtract: bool = False) -> tuple[tuple[int, str, int, int], ...]:
    """`count` problems (a, op, b, answer) within `limit`: additions, or mixed + and - (never negative)."""
    rng = random.Random(seed)
    out, seen = [], set()
    while len(out) < count:
        if subtract and len(out) % 2:
            a = rng.randint(4, limit)
            b = rng.randint(1, a - 1)
            p = (a, "-", b, a - b)
        else:
            a = rng.randint(1, limit - 1)
            b = rng.randint(1, limit - a)
            p = (a, "+", b, a + b)
        if p[:3] not in seen:
            seen.add(p[:3])
            out.append(p)
    return tuple(out)
