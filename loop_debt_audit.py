"""
loop_debt_audit.py

Demonstrates "loop debt": a verification loop that reports green far
more often than the work is actually correct, because the same model
that generated the change is also the one grading it.

This is not a hypothetical. It's the generator/evaluator conflict-of-
interest problem: a model asked to check its own output is biased
toward passing it, the same way it's a bad idea to let a student grade
their own exam. The fix in the loop-engineering literature is to keep
generation and verification as separate, independently-tunable stages
with different incentives -- not two calls to the same undifferentiated
model.

This script simulates 500 AI-generated pull requests with a hidden
"actually correct" ground truth, then compares two verification
strategies:

  1. self_grade   -- the generator also writes and grades its own tests.
     Modeled as a biased evaluator with a systematic false-positive lift.
  2. independent  -- a separate evaluator (mutation testing, held-out
     spec conformance checks, a distinct review model/agent, a human)
     with no incentive to agree with the generator.

Run:
    python3 loop_debt_audit.py
"""

import random

random.seed(7)

N_PRS = 500
TRUE_CORRECT_RATE = 0.62          # ground truth: how many PRs are actually right
SELF_GRADE_FALSE_POSITIVE = 0.55  # of the WRONG ones, how often self-grading calls them right
INDEPENDENT_FALSE_POSITIVE = 0.08 # of the WRONG ones, how often the independent check misses them
SELF_GRADE_FALSE_NEGATIVE = 0.03  # of the RIGHT ones, self-grading wrongly flags as failing
INDEPENDENT_FALSE_NEGATIVE = 0.05 # of the RIGHT ones, independent check wrongly flags as failing


def generate_prs(n):
    return [random.random() < TRUE_CORRECT_RATE for _ in range(n)]


def self_grade(is_correct):
    if is_correct:
        return random.random() > SELF_GRADE_FALSE_NEGATIVE
    return random.random() < SELF_GRADE_FALSE_POSITIVE


def independent_grade(is_correct):
    if is_correct:
        return random.random() > INDEPENDENT_FALSE_NEGATIVE
    return random.random() < INDEPENDENT_FALSE_POSITIVE


def run():
    prs = generate_prs(N_PRS)
    true_correct = sum(prs)

    self_pass = sum(self_grade(c) for c in prs)
    indep_pass = sum(independent_grade(c) for c in prs)

    # loop debt: the gap between what the loop *reports* as green and
    # what's actually true, expressed as a rate.
    self_debt = (self_pass - true_correct) / N_PRS
    indep_debt = (indep_pass - true_correct) / N_PRS

    print(f"PRs simulated:              {N_PRS}")
    print(f"Actually correct (truth):   {true_correct} ({true_correct/N_PRS:.1%})")
    print()
    print(f"Self-graded 'green' count:  {self_pass} ({self_pass/N_PRS:.1%})")
    print(f"  -> loop debt vs. truth:   {self_debt:+.1%}")
    print()
    print(f"Independently graded 'green' count: {indep_pass} ({indep_pass/N_PRS:.1%})")
    print(f"  -> loop debt vs. truth:            {indep_debt:+.1%}")
    print()

    inflated_confidence = (self_pass - indep_pass) / N_PRS
    print(f"Confidence inflation from letting the generator grade itself: {inflated_confidence:+.1%}")
    print("This is the number a dashboard won't show you: it only ever sees the pass rate,")
    print("not the gap between the pass rate and the truth.")


if __name__ == "__main__":
    run()
