[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/wantorieta15/maze-a1/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/wantorieta15/maze-a1/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

# 64-Maze Blitz: Fastest Python Solver Wins

Shortest-path solver for batches of grid mazes. Python 3.13, standard
library only.

## How it runs

Grading mode: reads the single batch file from `/input/<id>.in` and writes
one answer line per maze to `/output/<id>.out`.

Fallback mode: if `/input` is missing or empty, reads the batch from stdin
and writes the answers to stdout (so the public sample check
`python3 main.py < sample.txt | python3 check_sample.py` works).

## Input / output

First line: `T` (1..64). Each maze: a line `R C`, then `R` lines of `C`
characters (`.` open, `#` wall, `S` start, `E` exit, exactly one `S` and
one `E`). One output line per maze: the minimum number of 4-directional
steps from `S` to `E`, or `-1` if unreachable.

## Strategy (speed is the score)

Breadth-first search, but the whole grid is one Python big integer, so a
whole BFS level is a handful of C-speed bigint operations instead of a
Python loop over cells:

- Each row's open cells (`.`, `S`, `E`) become bits of one integer
  (`open`); bit `r*C + (C-1-c)` is cell `(r, c)` (rows packed bottom-up,
  columns reversed inside each row so `int(row, 2)` maps directly).
- One BFS level from frontier `f` is
  `(((f & hi) >> 1) | ((f & lo) << 1) | (f >> C) | (f << C)) & open & ~visited`
  where `hi`/`lo` are masks that stop left/right moves from wrapping
  across row edges. The distance is the level number — no per-cell
  distance array, no visited set, no recursion.
- Input is read once as bytes and split on newlines; `S`/`E` are found
  with C-speed `bytes.find`; each row becomes bits with one
  `bytes.translate` + `int(..., 2)`.

Worst-case synthetic benchmark (64 open 120x120 mazes, S/E in opposite
corners — 921,600 cells, above the 250,000-cell hidden cap) runs in
~0.12 s including interpreter startup on this machine (Python 3.12;
the grader runs 3.13). A 17-maze batch of 120x120 winding-corridor
mazes (244,800 cells) takes ~0.11 s thanks to the cell-BFS fallback.
