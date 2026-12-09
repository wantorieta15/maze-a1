"""Fastest Python solver for batches of grid mazes.

Reads a batch from /input/<id>.in, writes answers to /output/<id>.out.
Falls back to stdin/stdout when /input is missing or empty.

Strategy: BFS where the whole grid is one Python big integer, so one BFS
level is a handful of C-speed bigint ops instead of a Python loop over
cells. Bit (R-1-r)*W + (C-c) is cell (r, c) with W = C+2: rows are packed
bottom-up with a wall bit of padding on each side, so int(row, 2) maps
directly and horizontal shifts cannot wrap between rows.
Distance is the level number: no per-cell distance array, no visited
set, no recursion. If the search is inside a long one-wide corridor
(frontier of one cell at two sparse checks 16 levels apart, in a maze
big enough for bigint levels to cost), it switches to a
padded-bytearray cell BFS for the remaining steps, where per-level
bigint work would dominate; anywhere else it stays with bigints.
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
        q, o = divmod(i, width)
        grid[(q + 1) * width + o] = 35
    f = []
    append = f.append
    v = frontier
    while v:
        lsb = v & -v
        i = lsb.bit_length() - 1
        v ^= lsb
        q, o = divmod(i, width)
        idx = (q + 1) * width + o
        grid[idx] = 35
        append(idx)
    tq, to = divmod(target, width)
    t = (tq + 1) * width + to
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
    # Pack rows bottom-up with one wall bit of padding on each side of
    # every row (stride W = C+2): row r occupies bits (R-1-r)*W ..
    # (R-r)*W-1, real column c sits at offset C-c inside its block, and
    # the two padding bits are always 0 in open_bits, so a horizontal
    # shift can never wrap into the next row's real cells.
    W = ncols + 2
    shift = (nrows - 1) * W
    for row in rows:
        bits = int(row.translate(_TRANS), 2)
        open_bits |= bits << (shift + 1)
        s = row.find(b"S")
        if s >= 0:
            start = shift + (ncols - s)
        e = row.find(b"E")
        if e >= 0:
            target = shift + (ncols - e)
        shift -= W

    frontier = 1 << start
    visited = frontier
    tbit = 1 << target
    dist = 0
    prev_thin = False
    # Cell BFS only pays when bigint levels are expensive (big maze);
    # on small mazes the ints are tiny and bigint levels are nearly free.
    may_switch = nrows * ncols >= 3000
    while True:
        nxt = (
            ((frontier >> 1) | (frontier << 1) | (frontier >> W) | (frontier << W))
            & open_bits
            & ~visited
        )
        dist += 1
        if nxt & tbit:
            return dist
        if not nxt:
            return -1
        if may_switch and dist & 15 == 0:
            # Sparse check (every 16 levels, so the bit_count is nearly
            # free): switch to cell BFS only if the frontier is a single
            # cell now and was at most 2 at the previous check. A
            # one-wide corridor stays that thin; an open field only dips
            # thin briefly, and a lone thin level is usually a
            # chokepoint before the maze widens again. The visited cap
            # bounds the cost of marking visited cells into the grid.
            nbc = nxt.bit_count()
            if (
                dist >= 32
                and nbc <= 1
                and prev_thin
                and visited.bit_count() <= 2048
            ):
                return _cell_finish(rows, nrows, ncols, visited, nxt, target, dist)
            prev_thin = nbc <= 2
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
