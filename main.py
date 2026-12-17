#!/usr/bin/env python3
"""Futoshiki Blitz: fastest inequality grid solver.

Reads a batch of Futoshiki puzzles and writes their unique solutions.

File mode (default): every ``*.in`` file in the input directory
(``$MAKEFUN_INPUT_DIR`` or ``/input``) is solved and written to the
same-named ``*.out`` file in the output directory
(``$MAKEFUN_OUTPUT_DIR`` or ``/output``).

Sample mode: if the input directory contains no ``*.in`` files, the
batch is read from stdin and the solutions are written to stdout.

Input format: first integer T, then per puzzle ``N K``, N rows of N
integers (0 = empty, 1..N = given), then K lines ``r1 c1 r2 c2``
(0-indexed) meaning grid[r1][c1] < grid[r2][c2].

Algorithm: bitmask domains per cell with constraint propagation
(singleton elimination over row/column peers, inequality arc
consistency on min/max bounds, hidden singles in every row/column)
plus dom/deg backtracking (minimum remaining values weighted by
inequality degree).  Standard library only.
"""

import os
import sys
from collections import deque
from pathlib import Path

# Popcount for every possible domain mask (N <= 8, so masks fit in a byte).
POPCOUNT = [bin(i).count("1") for i in range(256)]


class Solver:
    """Solve one Futoshiki puzzle of size N."""

    __slots__ = ("n", "cells", "full", "peers", "units", "less", "greater",
                 "bias", "_initial")

    def __init__(self, n, grid, inequalities):
        self.n = n
        self.cells = n * n
        self.full = (1 << n) - 1

        # Row/column peers of every cell.
        peers = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + cc for cc in range(n) if cc != c]
                ps += [rr * n + c for rr in range(n) if rr != r]
                peers.append(ps)
        self.peers = peers

        # Units (rows then columns) for hidden-single scans.
        units = [[r * n + c for c in range(n)] for r in range(n)]
        units += [[r * n + c for r in range(n)] for c in range(n)]
        self.units = units

        # Inequality adjacency: less[i] = cells that must be > cell i,
        # greater[i] = cells that must be < cell i.
        less = [[] for _ in range(self.cells)]
        greater = [[] for _ in range(self.cells)]
        for r1, c1, r2, c2 in inequalities:
            a = r1 * n + c1
            b = r2 * n + c2
            if a != b:
                less[a].append(b)
                greater[b].append(a)
        self.less = less
        self.greater = greater

        # Value-ordering bias: a cell that must be smaller than many
        # others probably takes a small value, and vice versa.
        self.bias = [len(less[i]) - len(greater[i])
                     for i in range(self.cells)]

        self._initial = []
        for r in range(n):
            for c in range(n):
                v = grid[r][c]
                self._initial.append((1 << (v - 1)) if v else self.full)

    # -- constraint propagation -------------------------------------

    def _propagate(self, dom, queue):
        """Propagate from the queued cells; mutate dom.

        Returns True if the domains stay consistent, False on a
        contradiction (some cell's domain becomes empty).
        """
        peers = self.peers
        less = self.less
        greater = self.greater
        in_queue = [False] * self.cells
        for i in queue:
            in_queue[i] = True
        q = deque(queue)

        while True:
            while q:
                i = q.popleft()
                in_queue[i] = False
                mask = dom[i]
                if mask == 0:
                    return False

                # Singleton: its value is banned from row/column peers.
                if mask & (mask - 1) == 0:
                    for p in peers[i]:
                        if dom[p] & mask:
                            new = dom[p] & ~mask
                            if new == 0:
                                return False
                            dom[p] = new
                            if not in_queue[p]:
                                in_queue[p] = True
                                q.append(p)

                # Inequality arc consistency.
                # i < b  =>  b must exceed min(i).
                lo = (mask & -mask).bit_length()  # smallest value in mask
                if less[i]:
                    banned = (1 << lo) - 1  # values <= lo
                    for b in less[i]:
                        if dom[b] & banned:
                            new = dom[b] & ~banned
                            if new == 0:
                                return False
                            dom[b] = new
                            if not in_queue[b]:
                                in_queue[b] = True
                                q.append(b)
                # a < i  =>  a must stay below max(i).
                hi = mask.bit_length()  # largest value in mask
                if greater[i]:
                    allowed = (1 << (hi - 1)) - 1  # values < hi
                    for a in greater[i]:
                        if dom[a] & ~allowed:
                            new = dom[a] & allowed
                            if new == 0:
                                return False
                            dom[a] = new
                            if not in_queue[a]:
                                in_queue[a] = True
                                q.append(a)

            # Queue drained: look for hidden singles.  If a value fits
            # in exactly one cell of a row/column, that cell is forced.
            forced = self._hidden_singles(dom)
            if forced is None:
                return False
            if not forced:
                return True
            for i in forced:
                if not in_queue[i]:
                    in_queue[i] = True
                    q.append(i)

    def _hidden_singles(self, dom):
        """Assign every hidden single in dom.

        Returns the list of newly assigned cells, [] if there are
        none, or None if some value has no home in a unit.
        """
        n = self.n
        assigned = []
        for unit in self.units:
            # Count, per value, how many cells can still take it and
            # remember the last such cell.
            count = [0] * (n + 1)
            where = [-1] * (n + 1)
            for i in unit:
                mask = dom[i]
                while mask:
                    bit = mask & -mask
                    v = bit.bit_length()
                    count[v] += 1
                    where[v] = i
                    mask ^= bit
            for v in range(1, n + 1):
                if count[v] == 0:
                    return None
                if count[v] == 1:
                    i = where[v]
                    bit = 1 << (v - 1)
                    if dom[i] != bit:
                        dom[i] = bit
                        assigned.append(i)
        return assigned

    # -- search ------------------------------------------------------

    def solve(self):
        """Return the solved grid as a list of rows of ints."""
        dom = list(self._initial)
        if not self._propagate(dom, range(self.cells)):
            raise ValueError("puzzle has no solution")
        solved = self._search(dom)
        if solved is None:
            raise ValueError("puzzle has no solution")
        n = self.n
        return [[solved[r * n + c].bit_length() for c in range(n)]
                for r in range(n)]

    def _search(self, dom):
        """MRV backtracking over propagated domains.

        ``dom`` must already be fully propagated.  Returns a solved
        domain list (all singletons) or None.
        """
        # Pick the next cell by dom/deg: fewest candidates (MRV)
        # weighted by how many inequalities the cell takes part in.
        # This avoids the thrashing plain MRV shows on sparse,
        # inequality-heavy grids.
        best = -1
        best_key = None
        for i, mask in enumerate(dom):
            size = POPCOUNT[mask]
            if size > 1:
                degree = len(self.less[i]) + len(self.greater[i])
                key = (size / (degree + 1), size)
                if best_key is None or key < best_key:
                    best_key = key
                    best = i
        if best < 0:
            return dom  # every cell assigned

        mask = dom[best]
        values = []
        m = mask
        while m:
            bit = m & -m
            values.append(bit)
            m ^= bit
        if self.bias[best] < 0:
            values.reverse()  # this cell should be large: try big first

        for bit in values:
            child = list(dom)
            child[best] = bit
            if self._propagate(child, (best,)):
                result = self._search(child)
                if result is not None:
                    return result
        return None


def solve_batch(text):
    """Solve every puzzle in ``text``; return the output text."""
    data = list(map(int, text.split()))
    if not data:
        return ""
    pos = 0
    t = data[pos]
    pos += 1
    out_lines = []
    for _ in range(t):
        n, k = data[pos], data[pos + 1]
        pos += 2
        grid = []
        for _r in range(n):
            grid.append(data[pos:pos + n])
            pos += n
        inequalities = []
        for _i in range(k):
            inequalities.append(tuple(data[pos:pos + 4]))
            pos += 4
        solved = Solver(n, grid, inequalities).solve()
        out_lines.extend(" ".join(map(str, row)) for row in solved)
    return "\n".join(out_lines) + ("\n" if out_lines else "")


def main():
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR") or "/input")
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")

    in_files = []
    if input_dir.is_dir():
        in_files = sorted(input_dir.glob("*.in"))

    if in_files:
        output_dir.mkdir(parents=True, exist_ok=True)
        for in_path in in_files:
            result = solve_batch(in_path.read_text())
            (output_dir / (in_path.stem + ".out")).write_text(result)
    else:
        # Sample mode: stdin -> stdout.
        text = sys.stdin.read()
        if text.strip():
            sys.stdout.write(solve_batch(text))


if __name__ == "__main__":
    main()
