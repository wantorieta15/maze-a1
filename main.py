"""Fastest Python solver for batches of grid mazes.

Reads a batch from /input/<id>.in, writes answers to /output/<id>.out.
Falls back to stdin/stdout when /input is missing or empty.

Strategy: BFS where the whole grid is one Python big integer, so one BFS
level is a handful of C-speed bigint ops instead of a Python loop over
cells. Bit r*C + (C-1-c) is cell (r, c): rows are packed bottom-up and
columns are reversed inside each row, so int(row, 2) maps directly.
Distance is the level number: no per-cell distance array, no visited
set, no recursion. If the search runs long with a thin frontier (a long
winding corridor, where per-level bigint work would dominate), it
switches to a padded-bytearray cell BFS for the remaining steps.
Only the standard library is used.
"""

import os
import sys

# '.' 'S' 'E' -> '1' (open), '#' -> '0', for int(row, 2).
_TRANS = bytes.maketrans(b".SE#", b"1110")


def _cell_finish(rows, nrows, ncols, visited, frontier, target, dist):
    """Continue a BFS in cell form (padded bytearray grid).

    Used when the bigint BFS has run long with a thin frontier (a long
    winding corridor): there the per-level bigint cost beats per-cell
    cost, so finish the remaining steps cell by cell. `visited` covers
    levels 0..dist-1, `frontier` is the level-`dist` frontier, both as
    bit positions in the same layout as _solve_maze.
    """
    width = ncols + 2
    grid = bytearray(b"#" * ((nrows + 2) * width))
    for rr in range(nrows):
        row = rows[nrows - 1 - rr]
        base = (rr + 1) * width + 1
        grid[base:base + ncols] = row[::-1]
    v = visited
    while v:
        lsb = v & -v
        i = lsb.bit_length() - 1
        v ^= lsb
        q, o = divmod(i, ncols)
        grid[(q + 1) * width + 1 + o] = 35
    f = []
    append = f.append
    v = frontier
    while v:
        lsb = v & -v
        i = lsb.bit_length() - 1
        v ^= lsb
        q, o = divmod(i, ncols)
        idx = (q + 1) * width + 1 + o
        grid[idx] = 35
        append(idx)
    tq, to = divmod(target, ncols)
    t = (tq + 1) * width + 1 + to
    head = 0
    d = dist
    while head < len(f):
        end = len(f)
        d += 1
        while head < end:
            cur = f[head]
            head += 1
            n = cur - width
            if grid[n] != 35:
                if n == t:
                    return d
                grid[n] = 35
                f.append(n)
            n = cur + width
            if grid[n] != 35:
                if n == t:
                    return d
                grid[n] = 35
                f.append(n)
            n = cur - 1
            if grid[n] != 35:
                if n == t:
                    return d
                grid[n] = 35
                f.append(n)
            n = cur + 1
            if grid[n] != 35:
                if n == t:
                    return d
                grid[n] = 35
                f.append(n)
    return -1


def _solve_maze(rows, nrows, ncols):
    """Minimum steps from S to E in one maze, or -1."""
    open_bits = 0
    start = -1
    target = -1
    # Pack rows bottom-up: row r occupies bits (R-1-r)*C .. (R-r)*C-1,
    # and inside a row bit (C-1-c) is column c.
    shift = (nrows - 1) * ncols
    for row in rows:
        bits = int(row.translate(_TRANS), 2)
        open_bits |= bits << shift
        s = row.find(b"S")
        if s >= 0:
            start = shift + (ncols - 1 - s)
        e = row.find(b"E")
        if e >= 0:
            target = shift + (ncols - 1 - e)
        shift -= ncols

    full = (1 << (nrows * ncols)) - 1
    # One C-bit block of 1s per row.
    rep = full // ((1 << ncols) - 1)
    # Move to c+1 (bit -1): source must not be the last column (bit 0).
    mask_hi = full ^ rep
    # Move to c-1 (bit +1): source must not be the first column (top bit).
    mask_lo = full ^ (rep << (ncols - 1))

    frontier = 1 << start
    visited = frontier
    tbit = 1 << target
    dist = 0
    while True:
        nxt = (
            ((frontier & mask_hi) >> 1)
            | ((frontier & mask_lo) << 1)
            | (frontier >> ncols)
            | (frontier << ncols)
        ) & open_bits & ~visited
        dist += 1
        if nxt & tbit:
            return dist
        if not nxt:
            return -1
        if dist >= 256 and nxt.bit_count() <= 24:
            # Long thin corridor ahead: per-level bigint work would
            # dominate, so finish cell by cell instead.
            return _cell_finish(rows, nrows, ncols, visited, nxt, target, dist)
        visited |= nxt
        frontier = nxt


def solve(data):
    lines = data.split(b"\n")
    total = int(lines[0])
    pos = 1
    out = []
    append = out.append
    for _ in range(total):
        r, c = lines[pos].split()
        pos += 1
        nrows = int(r)
        ncols = int(c)
        append(str(_solve_maze(lines[pos:pos + nrows], nrows, ncols)))
        pos += nrows
    return ("\n".join(out) + "\n").encode()


def main():
    data = None
    outpath = None
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        names.sort()
        name = names[0]
        with open(os.path.join("/input", name), "rb") as fh:
            data = fh.read()
        os.makedirs("/output", exist_ok=True)
        stem = name[:-3] if name.endswith(".in") else name
        outpath = os.path.join("/output", stem + ".out")
    else:
        data = sys.stdin.buffer.read()
    result = solve(data)
    if outpath is not None:
        with open(outpath, "wb") as fh:
            fh.write(result)
    else:
        sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
