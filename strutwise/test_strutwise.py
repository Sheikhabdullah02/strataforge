import json
import unittest
from pathlib import Path

import strutwise as s

FRAME = json.loads((Path(__file__).parent / "frame.json").read_text())


class Frame(unittest.TestCase):
    def test_forces_match_joint_equilibrium_by_hand(self):
        bars = {n: b["force_kN"] for n, b in s.solve(FRAME)["bars"].items()}
        for name, by_hand in {"AC": 0, "CD": 120, "AD": -120 * 13**0.5 / 3, "BD": 180}.items():
            self.assertAlmostEqual(bars[name], by_hand, 6)

    def test_reactions_balance_the_loads(self):
        r = s.solve(FRAME)["reactions_kN"]
        for got, want in zip(r["A"] + r["B"], [80, 120, -180, 0]):
            self.assertAlmostEqual(got, want, 6)

    def test_movement_agrees_with_virtual_work_and_tedds(self):
        move = s.solve(FRAME)["movement_mm"]
        for joint, tedds in {"C": (0, -6.7), "D": (2.0, -4.7)}.items():
            for axis in (0, 1):
                self.assertAlmostEqual(move[joint][axis], s.movement_by_virtual_work(FRAME, joint, axis), 9)
                self.assertAlmostEqual(move[joint][axis], tedds[axis], delta=0.05)

    def test_diagonal_buckles(self):
        euler, resist = s.buckling(60.3, 5.0, 13**0.5, 210, 355)
        self.assertAlmostEqual(euler, 53.4, delta=0.1)
        self.assertLess(resist, euler)

    def test_loose_frame_is_refused(self):
        with self.assertRaises(ValueError):
            s.solve(dict(FRAME, bars=[["A", "C"], ["C", "D"], ["B", "D"]]))


if __name__ == "__main__":
    unittest.main()
