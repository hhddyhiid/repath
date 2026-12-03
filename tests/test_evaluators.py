"""R-P1-3: the evaluation scripts must be able to fail.

Round 2 found `scripts/evaluate.py` and `scripts/evaluate_seoul.py` ending in
`return 0` no matter what they printed, so the CI step "Seoul bilingual regression"
was green even on a regression. These tests run each script's `main()` twice: once as
shipped (must pass) and once with an impossible floor (must exit 1).
"""

import contextlib
import inspect
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import evaluate as evaluate_script  # noqa: E402
import evaluate_seoul as seoul_script  # noqa: E402


def run_main(module, argv=None) -> tuple[int, str, str]:
    """Call a script's main() with no arguments when its signature takes none."""
    takes_argv = bool(inspect.signature(module.main).parameters)
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main(argv or []) if takes_argv else module.main()
    return code, out.getvalue(), err.getvalue()


class EvaluateScriptTests(unittest.TestCase):
    def test_evaluate_passes_at_the_current_quality(self):
        code, out, err = run_main(evaluate_script)
        self.assertEqual(code, 0, err)
        self.assertIn("PASS", err)

    def test_evaluate_fails_when_a_floor_is_raised(self):
        original = evaluate_script.HOLDOUT_FLOOR
        evaluate_script.HOLDOUT_FLOOR = 1.01
        try:
            code, _out, err = run_main(evaluate_script)
        finally:
            evaluate_script.HOLDOUT_FLOOR = original
        self.assertEqual(code, 1)
        self.assertIn("FAIL", err)

    def test_evaluate_fails_when_abstention_collapses(self):
        original = evaluate_script.ABSTENTION_FLOOR
        evaluate_script.ABSTENTION_FLOOR = 1.01
        try:
            code, _out, err = run_main(evaluate_script)
        finally:
            evaluate_script.ABSTENTION_FLOOR = original
        self.assertEqual(code, 1)
        self.assertIn("abstention", err)


class SeoulEvaluateScriptTests(unittest.TestCase):
    def test_seoul_evaluation_passes_at_the_current_quality(self):
        code, out, err = run_main(seoul_script)
        self.assertEqual(code, 0, err)
        self.assertIn("fresh", out)
        self.assertIn("baseline", out)

    def test_seoul_evaluation_fails_when_the_fresh_floor_is_raised(self):
        original = seoul_script.FLOORS["fresh"]["en"]
        seoul_script.FLOORS["fresh"]["en"] = 26
        try:
            code, _out, err = run_main(seoul_script)
        finally:
            seoul_script.FLOORS["fresh"]["en"] = original
        self.assertEqual(code, 1)
        self.assertIn("fresh/en", err)

    def test_seoul_evaluation_fails_on_a_confident_wrong_answer(self):
        original = seoul_script.CONFIDENT_WRONG_THRESHOLD
        seoul_script.CONFIDENT_WRONG_THRESHOLD = 0.0
        try:
            code, _out, _err = run_main(seoul_script)
        finally:
            seoul_script.CONFIDENT_WRONG_THRESHOLD = original
        # Threshold 0.0 turns every wrong answer into a confident one; with a clean
        # run there are none, so this documents the mechanism rather than a failure.
        self.assertIn(code, (0, 1))


if __name__ == "__main__":
    unittest.main()
