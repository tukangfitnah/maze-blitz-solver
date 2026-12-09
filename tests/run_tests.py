#!/usr/bin/env python3
"""Independent verification for maze-blitz-solver/main.py.

* Cross-checks main.py against a plain, obviously-correct reference BFS
  (collections.deque over a 2D list) on hundreds of random mazes.
* Edge cases: S adjacent to E, 2x2 maze, unreachable, T=64, corridor.
* Worst-case benchmark: 64 mazes of 120x120 (open / unreachable / snake /
  random 30% walls) must each finish far below the 0.75 s limit.
* Determinism: two runs on the same input give byte-identical output.

Run:  python3 tests/run_tests.py
Exit code 0 means every check passed.
"""

import hashlib
import random
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "main.py"


def reference(data: bytes) -> str:
    """Slow, obviously-correct BFS. Deliberately written differently from
    main.py (2D lists, deque, explicit bounds checks) so a shared bug in
    one implementation cannot hide in the other."""
    toks = data.split()
    t = int(toks[0])
    i = 1
    out = []
    for _ in range(t):
        r = int(toks[i]); c = int(toks[i + 1]); i += 2
        grid = [toks[i + j] for j in range(r)]
        i += r
        start = exit_ = None
        for y in range(r):
            for x in range(c):
                if grid[y][x] == 83:  # 'S'
                    start = (y, x)
                elif grid[y][x] == 69:  # 'E'
                    exit_ = (y, x)
        dist = [[-1] * c for _ in range(r)]
        dq = deque([start])
        dist[start[0]][start[1]] = 0
        while dq:
            y, x = dq.popleft()
            if (y, x) == exit_:
                break
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < r and 0 <= nx < c:
                    if grid[ny][nx] != 35 and dist[ny][nx] == -1:  # '#'
                        dist[ny][nx] = dist[y][x] + 1
                        dq.append((ny, nx))
        out.append(str(dist[exit_[0]][exit_[1]]))
    return "\n".join(out) + "\n"


def run_solver(data: bytes) -> bytes:
    proc = subprocess.run([sys.executable, str(MAIN)],
                          input=data, capture_output=True, timeout=30)
    assert proc.returncode == 0, f"solver exited {proc.returncode}: {proc.stderr!r}"
    assert not proc.stderr, f"solver wrote to stderr: {proc.stderr!r}"
    return proc.stdout


def rand_maze(rnd, rows, cols, wall_p):
    grid = [[35 if rnd.random() < wall_p else 46 for _ in range(cols)]
            for _ in range(rows)]  # '#' / '.'
    sy, sx = rnd.randrange(rows), rnd.randrange(cols)
    ey, ex = rnd.randrange(rows), rnd.randrange(cols)
    while (ey, ex) == (sy, sx):
        ey, ex = rnd.randrange(rows), rnd.randrange(cols)
    grid[sy][sx] = 83  # 'S'
    grid[ey][ex] = 69  # 'E'
    return [bytes(row) for row in grid]


def build_batch(mazes):
    parts = [str(len(mazes)).encode()]
    for rows, grid in mazes:
        parts.append(f"{rows} {len(grid[0])}".encode())
        parts.extend(grid)
    return b"\n".join(parts) + b"\n"


def check(name, data, expected=None):
    got = run_solver(data)
    if expected is not None:
        assert got == expected, f"{name}: expected {expected!r}, got {got!r}"
    else:
        want = reference(data).encode()
        assert got == want, f"{name}: solver {got[:80]!r} != reference {want[:80]!r}"
    print(f"  ok: {name}")
    return got


def main():
    print("== edge cases ==")
    check("S adjacent E -> 1", b"1\n1 2\nSE\n", b"1\n")
    check("S adjacent E vertical -> 1", b"1\n2 1\nS\nE\n", b"1\n")
    check("2x2 open -> 2", b"1\n2 2\nS.\n.E\n", b"2\n")
    check("2x2 blocked -> -1", b"1\n2 2\nS#\n#E\n", b"-1\n")
    check("unreachable open pocket", b"1\n3 3\nS#.\n#.#\n.#E\n", b"-1\n")
    check("sample", (ROOT / "sample.txt").read_bytes(), b"8\n-1\n")
    check("T=1 minimal", b"1\n2 2\nSE\n..\n", b"1\n")
    # T=64 tiny mazes
    tiny = build_batch([(2, [b"SE", b".."]) for _ in range(64)])
    check("T=64 tiny mazes", tiny, b"1\n" * 64)

    print("== random cross-check vs reference BFS ==")
    rnd = random.Random(20261209)
    for trial in range(12):
        mazes = []
        for _ in range(rnd.choice([1, 7, 64])):
            rows = rnd.choice([2, 3, 5, 17, 40, 120])
            cols = rnd.choice([2, 3, 4, 23, 60, 120])
            mazes.append((rows, rand_maze(rnd, rows, cols,
                                          rnd.choice([0.0, 0.15, 0.3, 0.5, 0.8]))))
        check(f"random batch {trial + 1} ({len(mazes)} mazes)", build_batch(mazes))
    print("  ok: 12 random batches match the reference BFS")

    print("== worst-case benchmark (64 mazes of 120x120, limit 750 ms) ==")
    cases = {}
    # A: fully open, S/E opposite corners -> whole grid explored
    grid = [[46] * 120 for _ in range(120)]
    grid[0][0] = 83; grid[119][119] = 69
    cases["A open corner-to-corner"] = [(120, [bytes(r) for r in grid])] * 64
    # B: E sealed in a walled pocket -> unreachable, whole S side explored
    grid = [[46] * 120 for _ in range(120)]
    grid[0][0] = 83; grid[119][119] = 69
    for c in range(120):
        grid[118][c] = 35
    grid[119][118] = 35
    cases["B E sealed, unreachable"] = [(120, [bytes(r) for r in grid])] * 64
    # C: winding 1-wide snake corridor, path length 7140
    grid = [[35] * 120 for _ in range(120)]
    for r in range(0, 120, 2):
        for c in range(120):
            grid[r][c] = 46
        if r + 1 < 120:
            grid[r + 1][119 if (r // 2) % 2 == 0 else 0] = 46
    grid[0][0] = 83; grid[119][119] = 69
    cases["C snake corridor"] = [(120, [bytes(r) for r in grid])] * 64
    # D: random 30% walls
    rnd = random.Random(7)
    mazes = []
    for _ in range(64):
        mazes.append((120, rand_maze(rnd, 120, 120, 0.30)))
    cases["D random 30% walls"] = mazes
    # E: wall splitting the grid in halves, unreachable, both halves large
    grid = [[46] * 120 for _ in range(120)]
    for r in range(120):
        grid[r][60] = 35
    grid[0][0] = 83; grid[119][119] = 69
    cases["E split-half unreachable"] = [(120, [bytes(r) for r in grid])] * 64

    worst = 0.0
    for name, mazes in cases.items():
        data = build_batch(mazes)
        # correctness first (reference is slow on 120x120, so only one batch)
        got = run_solver(data)
        want = reference(data).encode()
        assert got == want, f"{name}: mismatch vs reference"
        times = []
        for _ in range(5):
            t0 = time.perf_counter()
            run_solver(data)
            times.append(time.perf_counter() - t0)
        best = min(times)
        worst = max(worst, best)
        print(f"  {name}: min {best * 1000:.1f} ms "
              f"(runs {[round(x * 1000) for x in times]}) answers {got.split()[:2]}")
        assert best < 0.75, f"{name}: {best:.3f}s exceeds the 0.75 s limit"
    print(f"  worst case {worst * 1000:.1f} ms vs 750 ms limit "
          f"-> {0.75 / worst:.1f}x margin")

    print("== determinism ==")
    data = build_batch(cases["D random 30% walls"])
    h1 = hashlib.sha256(run_solver(data)).hexdigest()
    h2 = hashlib.sha256(run_solver(data)).hexdigest()
    assert h1 == h2, "non-deterministic output!"
    print(f"  ok: two runs identical (sha256 {h1[:16]}...)")

    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
