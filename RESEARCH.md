# RESEARCH.md — 64-Maze Blitz: Fastest Python Solver Wins

Bounty: https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142
Prize: $2 (1st $1 / 2nd $0.60 / 3rd $0.40). Free entry, no fee.
Deadline: 2026-12-15T01:00:00Z (15 Des 2026 08:00 WIB).
Harness: program/v1. Entrypoint: `main.py`, Python 3.13, stdlib only.
Limit: every hidden test under 0.75 s; fastest total CPU time wins.

## 1. What the brief actually requires

- Input batch: line 1 is `T` (1..64); each maze starts with `R C`
  (2 <= R, C <= 120), then R rows of C chars (`.`, `#`, `S`, `E`).
- Output: one line per maze — minimum 4-directional steps from `S` to `E`,
  or `-1` when unreachable.
- The brief text says the program reads `/input/<id>.in` and writes
  `/output/<id>.out`, but the bounty's own sample check runs
  `python3 main.py < sample.txt | python3 check_sample.py` — i.e. stdin
  to stdout. Both modes are real possibilities, so `main.py` supports
  three invocation styles and picks by what is actually present:
  1. `python3 main.py <in> [out]` — explicit file paths;
  2. piped stdin with data — read stdin, write answers to stdout;
  3. no piped input — solve every `/input/*.in` into `/output/*.out`.
  The choice is made from observable state (argv, `isatty`, non-empty
  stdin, files under `/input`), never from a guess about the harness.

## 2. Algorithm choice: BFS, and why nothing fancier helps

- All edges cost 1, so breadth-first search is the exact shortest path;
  Dijkstra/A* add overhead for zero benefit (an admissible heuristic
  such as Manhattan distance cannot prune an exact BFS below the
  worst-case full-grid exploration, and the hidden tests are graded on
  worst-case time, not on easy cases).
- The worst case is fixed by the spec: 64 mazes x 120x120 = 921,600
  cells, each visited once with 4 neighbour checks. The whole contest
  is therefore a constant-factor race in CPython, not an algorithmic one.
- Bidirectional BFS was benchmarked as the main alternative (see §4):
  it wins only when the exit sits in a tiny sealed pocket and loses on
  the full-exploration cases that define the time limit, so it was
  rejected. A single BFS has the best worst case.

## 3. Constant-factor optimisations used (all standard practice)

1. **Wall padding.** The grid is built as one flat `bytearray` with a
   one-cell `#` border, so neighbour lookups never need bounds checks.
2. **Visited-marking in place.** A visited cell is overwritten with `#`,
   so one byte test per neighbour covers both "is it a wall" and
   "was it visited" — no separate visited array, no second memory
   access per neighbour.
3. **Level-by-level frontier.** The frontier is a plain list used as a
   queue with a head index; the level counter *is* the distance, so no
   distance array is stored or read.
4. **Early exit on generation.** The exit is tested when a neighbour is
   generated, not when it is popped, so the search stops the moment the
   shortest distance is known.
5. **C-level parsing.** The whole input is read as bytes and split once
   (`bytes.split()`); `S`/`E` are found with C-level `bytearray.find`.
6. **Single output write.** All answers are joined and written once.

Rejected: `collections.deque` (list + head index measured faster),
a neighbour-offset tuple loop (slower than unrolled checks),
`numpy` (may not exist in the grader sandbox; no need — see §4),
`multiprocessing` (the prize is for fastest *total CPU time*; extra
processes would not reduce it and could exceed it).

## 4. Benchmarks (this VM: Python 3.12.3, shared 1.5 CPU)

Two implementations were written from scratch and timed on the same
generated inputs (5 runs each, best shown; in-process timing):

| Case (64 mazes of 120x120) | Single BFS | Bidirectional BFS |
|---|---|---|
| A. Fully open, S/E opposite corners (whole grid explored) | **265 ms** | 474 ms |
| B. E sealed in a pocket, unreachable | 259 ms | **2 ms** |
| C. Random, 30% walls | 131 ms | 127 ms |
| D. Winding 1-wide snake corridor (path 7,140) | **218 ms** | 328 ms |
| E. Short path (S adjacent E) | 2 ms | 2 ms |

A second round compared three single-BFS micro-variants (plain,
locals-bound, while-loop frontier); they were within noise of each
other (worst case 261–267 ms), so the plain locals-bound form shipped.

Final shipped solver, measured end-to-end as a subprocess (includes
interpreter start-up, the way the grader runs it):

| Case | Time | Answers |
|---|---|---|
| A open corner-to-corner | 311 ms | 238 |
| B E sealed, unreachable | 311 ms | -1 |
| C snake corridor | 260 ms | 7140 |
| D random 30% walls | 140 ms | 48, 15, ... |
| E wall splitting grid in halves, unreachable | 179 ms | -1 |

Worst case **~311 ms vs the 750 ms limit — a 2.4x margin**. Even on a
grader machine 2x slower than this VM the worst case stays under the
limit. The harness runs Python 3.13; 3.13 was not installed on this VM,
but the code uses only stable stdlib behaviour present since 3.6
(`bytearray.find(int)`, `bytes.split`, `glob`, `os.makedirs`).

## 5. Authorship

Every line of `main.py` was written by the building agent in this
session from the design above. No code was copied from any source:
the BFS approach is the textbook algorithm, and the optimisations in
§3 are standard practice re-derived here and validated by the agent's
own benchmarks. The reference BFS in `tests/run_tests.py` was written
independently (2D lists, deque, explicit bounds checks) so that a
shared bug cannot hide in both implementations.
