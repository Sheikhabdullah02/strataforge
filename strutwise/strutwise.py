"""Forces, movement and buckling of a flat pin-jointed frame.

Usage: python strutwise.py frame.json [--figure frame.png]
"""
import json
import math
import sys

import numpy as np

# Hot-finished round steel tubes: outside diameter and wall, mm
TUBES = [(60.3, 5.0), (76.1, 5.0), (88.9, 5.0), (114.3, 5.0), (139.7, 5.0), (168.3, 5.0), (193.7, 5.0)]


def tube(diameter, wall):
    """Area (mm2) and second moment of area (mm4)."""
    inner = diameter - 2 * wall
    return math.pi * (diameter**2 - inner**2) / 4, math.pi * (diameter**4 - inner**4) / 64


def solve(frame):
    """Direct stiffness method. Forces in kN (tension positive), movement in mm."""
    names = list(frame["joints"])
    xy = np.array([frame["joints"][n] for n in names], float) * 1000
    at = {n: i for i, n in enumerate(names)}
    area, _ = tube(*frame["tube_mm"])
    young = frame["young_kN_per_mm2"]
    size = 2 * len(names)
    stiffness, load = np.zeros((size, size)), np.zeros(size)
    bars = {}
    for a, b in frame["bars"]:
        i, j = at[a], at[b]
        length = float(np.linalg.norm(xy[j] - xy[i]))
        if length == 0:
            raise ValueError(f"bar {a}{b} has no length")
        c, s = (xy[j] - xy[i]) / length
        dofs, direction = [2 * i, 2 * i + 1, 2 * j, 2 * j + 1], np.array([-c, -s, c, s])
        stiffness[np.ix_(dofs, dofs)] += young * area / length * np.outer(direction, direction)
        bars[a + b] = (length, dofs, direction)
    for joint, (fx, fy) in frame["loads_kN"].items():
        load[2 * at[joint]:2 * at[joint] + 2] += fx, fy
    held = [2 * at[n] + k for n in frame["pinned"] for k in (0, 1)]
    free = [k for k in range(size) if k not in held]
    part = stiffness[np.ix_(free, free)]
    if np.linalg.cond(part) > 1e12:
        raise ValueError("the frame can move freely: add a bar or a support")
    move = np.zeros(size)
    move[free] = np.linalg.solve(part, load[free])
    reaction = stiffness @ move - load
    return {
        "bars": {n: {"length_m": L / 1000, "force_kN": float(young * area / L * (d @ move[k]))} for n, (L, k, d) in bars.items()},
        "movement_mm": {n: move[2 * at[n]:2 * at[n] + 2].tolist() for n in names},
        "reactions_kN": {n: reaction[2 * at[n]:2 * at[n] + 2].tolist() for n in frame["pinned"]},
    }


def movement_by_virtual_work(frame, joint, axis):
    """An independent check: movement = sum of n N L / EA, with n from a 1 kN load at the joint."""
    unit = dict(frame, loads_kN={joint: [1, 0] if axis == 0 else [0, 1]})
    real, small = solve(frame)["bars"], solve(unit)["bars"]
    area, _ = tube(*frame["tube_mm"])
    return sum(real[b]["force_kN"] * small[b]["force_kN"] * real[b]["length_m"] * 1000 for b in real) / (area * frame["young_kN_per_mm2"])


def buckling(diameter, wall, length_m, young, yield_strength):
    """Euler load and Eurocode 3 resistance (curve a, safety factor 1.0) of a pin-ended tube, kN."""
    area, inertia = tube(diameter, wall)
    euler = math.pi**2 * young * inertia / (length_m * 1000) ** 2
    squash = area * yield_strength / 1000
    slender = math.sqrt(squash / euler)
    phi = 0.5 * (1 + 0.21 * (slender - 0.2) + slender**2)
    return euler, squash * min(1, 1 / (phi + math.sqrt(phi**2 - slender**2)))


def report(frame):
    r = solve(frame)
    e, fy = frame["young_kN_per_mm2"], frame["yield_N_per_mm2"]
    print("Bar   length m   force kN")
    for n, b in r["bars"].items():
        kind = "no force" if abs(b["force_kN"]) < 1e-6 else "tension" if b["force_kN"] > 0 else "compression"
        print(f"{n:5}{b['length_m']:9.3f}{b['force_kN'] + 0.0:11.1f}  {kind}")
    print("\nJoint   right mm   up mm   by virtual work")
    for n, (x, y) in r["movement_mm"].items():
        if n not in frame["pinned"]:
            vx, vy = (movement_by_virtual_work(frame, n, k) for k in (0, 1))
            print(f"{n:5}{x:11.2f}{y:8.2f}{vx:11.2f}{vy:8.2f}")
    print()
    for n, b in r["bars"].items():
        push = -b["force_kN"]
        if push < 1e-6:
            continue
        euler, resist = buckling(*frame["tube_mm"], b["length_m"], e, fy)
        d, t = frame["tube_mm"]
        print(f"{n} is pushed with {push:.1f} kN. A {d} x {t} tube resists {resist:.1f} kN: {'safe' if resist >= push else 'IT BUCKLES'}")
        if resist < push:
            fit = next((s for s in TUBES if s[0] > d and buckling(*s, b["length_m"], e, fy)[1] >= push), None)
            print(f"  smallest listed tube that holds: {fit[0]} x {fit[1]}, {buckling(*fit, b['length_m'], e, fy)[1]:.1f} kN" if fit else "  no listed tube holds")
    return r


def draw(frame, r, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.7), facecolor="#0a1729")
    ax.set_facecolor("#0a1729")
    P = {n: np.array(p, float) for n, p in frame["joints"].items()}
    scale = 0.06 * max(np.ptp(list(P.values()), axis=0)) / max(np.linalg.norm(m) for m in r["movement_mm"].values())
    Q = {n: P[n] + scale * np.array(r["movement_mm"][n]) for n in P}
    for a, b in frame["bars"]:
        f = r["bars"][a + b]["force_kN"]
        colour = "#4a6b8a" if abs(f) < 1e-6 else "#2ce5d0" if f > 0 else "#ff9f6e"
        ax.plot(*zip(P[a], P[b]), color=colour, lw=6, solid_capstyle="round")
        ax.plot(*zip(Q[a], Q[b]), color="#9db3c4", lw=1.5, ls="--")
        ax.text(*(P[a] + P[b]) / 2, f"{abs(f):.0f} kN", color="#e8f2f7", ha="center", va="center", size=13, bbox=dict(fc="#0a1729", ec="none", pad=3))
    for n, p in P.items():
        ax.plot(*p, "s" if n in frame["pinned"] else "o", color="#e8f2f7", ms=12)
        ax.annotate(n, p, (-20 if p[0] == 0 else 14, -5), textcoords="offset points", color="#e8f2f7", size=15)
    ax.set_title("Pulled (teal), pushed (orange), exaggerated movement (dashed)", color="#e8f2f7", size=13)
    ax.set_aspect("equal")
    ax.margins(0.2)
    ax.axis("off")
    fig.savefig(path, dpi=150, facecolor=fig.get_facecolor(), bbox_inches="tight")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 4) or (len(sys.argv) == 4 and sys.argv[2] != "--figure"):
        sys.exit(__doc__)
    with open(sys.argv[1]) as f:
        frame = json.load(f)
    try:
        result = report(frame)
    except (KeyError, ValueError) as problem:
        sys.exit(f"cannot solve this frame: {problem}")
    if len(sys.argv) == 4:
        draw(frame, result, sys.argv[3])
