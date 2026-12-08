"""Verify the installed batch planner against independently calculated choices."""

import json
import subprocess
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "examples/demand.json"


def plan(path, *args):
    """Invoke the installed bakery planner with an optional profit floor."""
    return subprocess.run(
        ["bakery-batch-planner", str(path), *args], capture_output=True, text=True, timeout=5,
    )


class BakeryTests(unittest.TestCase):
    """Test expected and worst-case profits for feasible and infeasible plans."""

    def test_unconstrained_and_constrained_batches(self):
        """Choose different integer batches when the worst-case floor binds."""
        cases = [
            ([], 100, 120, 0, [0, 200]),
            (["--minimum-profit", "80"], 60, 104, 80, [80, 120]),
        ]
        for args, batch, expected, worst, profits in cases:
            with self.subTest(args=args):
                result = plan(FIXTURE, *args)
                self.assertEqual(result.returncode, 0, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["status"], "optimal")
                self.assertEqual(report["batch"], batch)
                self.assertEqual(Decimal(report["expected_profit"]), expected)
                self.assertEqual(Decimal(report["worst_profit"]), worst)
                self.assertEqual([Decimal(row["profit"]) for row in report["scenarios"]], profits)

    def test_infeasible_floor(self):
        """Return a distinct status and exit code when every batch misses the floor."""
        result = plan(FIXTURE, "--minimum-profit", "101")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), {"status": "infeasible"})

    def test_smallest_equal_profit_batch(self):
        """Resolve a tie with fractional money and reject an invalid weight total."""
        data = dict(capacity=4, price="2.50", unit_cost="1.25", scenarios=[
            dict(demand=1, probability="0.5"), dict(demand=3, probability="0.5"),
        ])
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "demand.json"
            source.write_text(json.dumps(data))
            result = plan(source)
            self.assertEqual(result.returncode, 0, result.stderr)
            chosen = json.loads(result.stdout)
            self.assertEqual((chosen["batch"], Decimal(chosen["expected_profit"])), (1, Decimal("1.25")))
            data["scenarios"][0]["probability"] = "0.6"
            source.write_text(json.dumps(data))
            invalid = plan(source)
        self.assertNotEqual(invalid.returncode, 0)
        self.assertIn("sum exactly to one", invalid.stderr)
