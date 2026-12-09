#!/usr/bin/env python3
"""64-Maze Blitz: fastest exact shortest-path solver for batches of grid mazes.

Reads a batch of 2D grid mazes and writes, one line per maze, the minimum
number of 4-directional steps from 'S' to 'E', or -1 when 'E' is unreachable.

Input format
------------
Line 1: integer T (1..64), the number of mazes.
Each maze: a line 'R C' (2 <= R, C <= 120), then R lines of C characters:
'.' open cell, '#' wall, 'S' start, 'E' exit.

How it is run
-------------
The grader may feed the batch either way, so both are supported:

* ``python3 main.py < batch.in`` — read stdin, write answers to stdout
  (this is the mode the bounty's own sample check uses);
* ``python3 main.py /input/<id>.in /output/<id>.out`` — explicit files;
* ``python3 main.py`` with no piped input — solve every ``/input/*.in``
  file and write the matching ``/output/*.out`` file.

Algorithm: breadth-first search, one maze at a time.
-----------------------------------------------
BFS on an unweighted grid gives the exact shortest path, and the first time
the exit is reached its distance is final, so the search stops there.

Three constant-factor choices keep the worst case (64 mazes of 120x120,
i.e. ~920k cells) far below the 0.75 s limit:

1. The grid is padded with a one-cell border of walls, so neighbour lookups
   never need bounds checks.
2. The grid is one flat ``bytearray`` and a visited cell is marked by
   overwriting it with ``'#'`` — a single byte test per neighbour covers
   both "is it a wall" and "was it visited".
3. The frontier is a plain list used as a queue with a head index, expanded
   level by level, so the level counter *is* the distance — no distance
   array is stored or read.

Only the standard library is used. The solver is fully deterministic:
no randomness, no wall-clock reads, no dict/set iteration order effects.
"""

import glob
import os
import sys

WALL = 35   # ord('#')
START = 83  # ord('S')
EXIT = 69   # ord('E')


def solve_one(tokens, pos):
    """Solve one maze starting at tokens[pos] ('R C' + R rows).

    Returns (answer, next_pos). ``answer`` is the shortest-path length
    from 'S' to 'E', or -1 when unreachable.
    """
    rows = int(tokens[pos])
    cols = int(tokens[pos + 1])
    pos += 2
    width = cols + 2  # padded row length

    # Flat padded grid: a wall border around the maze, one bytearray.
    grid = bytearray(b"#" * width)
    for _ in range(rows):
        grid += b"#" + tokens[pos] + b"#"
        pos += 1
    grid += b"#" * width

    start = grid.find(START)
    target = grid.find(EXIT)
    if start < 0 or target < 0:
        return -1, pos
    if start == target:
        return 0, pos

    grid[start] = WALL  # mark the start visited
    queue = [start]
    append = queue.append
    head = 0
    dist = 0

    while head < len(queue):
        end = len(queue)
        dist += 1
        for k in range(head, end):
            cell = queue[k]

            nxt = cell - width
            if grid[nxt] != WALL:
                if nxt == target:
                    return dist, pos
                grid[nxt] = WALL
                append(nxt)

            nxt = cell + width
            if grid[nxt] != WALL:
                if nxt == target:
                    return dist, pos
                grid[nxt] = WALL
                append(nxt)

            nxt = cell - 1
            if grid[nxt] != WALL:
                if nxt == target:
                    return dist, pos
                grid[nxt] = WALL
                append(nxt)

            nxt = cell + 1
            if grid[nxt] != WALL:
                if nxt == target:
                    return dist, pos
                grid[nxt] = WALL
                append(nxt)

        head = end

    return -1, pos


def solve(data):
    """Solve a whole batch; ``data`` is the raw input bytes.

    Returns the answers as one string, one line per maze.
    """
    tokens = data.split()
    if not tokens:
        return ""
    total = int(tokens[0])
    pos = 1
    answers = []
    for _ in range(total):
        if pos >= len(tokens):
            break
        answer, pos = solve_one(tokens, pos)
        answers.append(str(answer))
    return "\n".join(answers) + ("\n" if answers else "")


def _solve_file(in_path, out_path):
    with open(in_path, "rb") as fh:
        data = fh.read()
    result = solve(data)
    if out_path:
        with open(out_path, "w", encoding="ascii") as fh:
            fh.write(result)
    else:
        sys.stdout.write(result)


def main(argv):
    # Explicit files: main.py <in> [out]
    if len(argv) >= 2:
        _solve_file(argv[1], argv[2] if len(argv) >= 3 else None)
        return 0

    # Piped input on stdin -> answers on stdout (the bounty's sample mode).
    if not sys.stdin.isatty():
        data = sys.stdin.buffer.read()
        if data.strip():
            sys.stdout.write(solve(data))
            return 0

    # No piped input: batch mode over /input/*.in -> /output/*.out.
    in_files = sorted(glob.glob("/input/*.in"))
    if in_files:
        os.makedirs("/output", exist_ok=True)
        for in_path in in_files:
            stem = os.path.splitext(os.path.basename(in_path))[0]
            _solve_file(in_path, os.path.join("/output", stem + ".out"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
