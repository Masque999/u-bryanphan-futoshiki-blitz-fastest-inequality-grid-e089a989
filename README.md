[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Masque999/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/Masque999/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

# Futoshiki Blitz: Fastest Inequality Grid Solver

Solves batches of Futoshiki puzzles (Latin-square grids with
inequality constraints between cells). Each puzzle has a unique
solution; grid sizes range from 4x4 to 8x8, up to 32 puzzles per file.

## Usage

File mode (default): every `*.in` file in the input directory is
solved and written to the same-named `*.out` file in the output
directory. The directories come from the environment variables
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`, defaulting to `/input`
and `/output`.

```sh
python3 main.py
```

Sample mode: if the input directory contains no `*.in` files, the
batch is read from stdin and solutions are written to stdout.

```sh
python3 main.py < sample.in
```

## Input format

First line: `T`, the number of puzzles. For each puzzle:

- A line `N K` (grid size `N`, number of inequalities `K`).
- `N` lines of `N` integers: `0` for an empty cell, `1..N` for a given.
- `K` lines `r1 c1 r2 c2` (0-indexed), meaning
  `grid[r1][c1] < grid[r2][c2]`.

## Output format

For each puzzle, `N` lines of space-separated integers: the solved
grid, with every row and column containing `1..N` exactly once and
every inequality satisfied.

## Example

Input:

```
1
4 6
0 0 0 0
3 0 0 0
4 0 0 0
0 0 0 0
0 0 0 1
0 1 0 2
0 2 0 3
1 2 1 3
2 3 2 2
3 1 3 0
```

Output:

```
1 2 3 4
3 4 1 2
4 3 2 1
2 1 4 3
```

## Algorithm

Bitmask domains per cell with constraint propagation — singleton
elimination over row/column peers, inequality arc consistency on
min/max bounds, and hidden singles in every row and column — plus
dom/deg backtracking (minimum remaining values weighted by
inequality degree) with bias-aware value ordering. This
keeps even hard 8x8 puzzles fast in pure Python. Standard library
only; no dependencies.

## License

MIT — see [LICENSE](LICENSE).
