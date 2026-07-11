<div align="center">

# ⚙️ overshoot

### A control-theory demo for why AI coding loops go unstable, not just slow

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-1f6feb?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-30363d)](LICENSE)
[![No API key required](https://img.shields.io/badge/API%20key-none%20required-da3633)]()
[![Runtime](https://img.shields.io/badge/runs%20in-%3C1s-57606a)]()

</div>

<br>

<p align="center">
  <img src="diagram.png" alt="Generator → change → verify loop, with a delayed feedback signal" width="720">
</p>

<br>

## The idea in one line

**`overshoot`** is a control-theory term: push more gain through a feedback loop than its verification latency can absorb, and instead of converging faster, the system overshoots the target and oscillates.

That's exactly what happens to an AI coding loop when generation gets 50x faster and verification doesn't. Two tiny, runnable simulations here make that argument concrete instead of hand-wavy — no model calls, no API key, both run in under a second.

📖 Full writeup: **[Loop Engineering: Why Your AI Dev Process Is Oscillating, Not Converging](loop-engineering-article.md)**

<br>

## Quick start

```bash
git clone https://github.com/<your-username>/overshoot.git
cd overshoot
pip install -r requirements.txt
python3 loop_sim.py
python3 loop_debt_audit.py
```

<br>

## What's inside

| File | What it shows | Run it |
|---|---|---|
| `loop_sim.py` | Same correction gain, two verification latencies → one converges, one oscillates and diverges | `python3 loop_sim.py` |
| `loop_debt_audit.py` | A generator grading its own work vs. an independent evaluator, across 500 simulated PRs | `python3 loop_debt_audit.py` |

<br>

## 1 · The gain/latency problem

`loop_sim.py` models an AI dev loop as a first-order proportional controller with pure time delay:

- **`gain`** — how aggressively the agent corrects the codebase per tick
- **`latency`** — how many ticks pass before a verification signal (tests, CI, review) reports back

```python
def simulate(cfg: LoopConfig):
    """Run a delayed proportional-control loop and return the quality trace."""
    history = [cfg.start] * (cfg.latency + 1)
    quality = cfg.start
    for _ in range(cfg.steps):
        delayed_reading = history[-cfg.latency - 1] if cfg.latency > 0 else quality
        error = cfg.target - delayed_reading
        quality = quality + cfg.gain * error
        history.append(quality)
    return history[cfg.latency + 1:]
```

<p align="center">
  <img src="loop_stability.png" alt="Loop stability chart: same gain, different latency, converge or oscillate" width="720">
</p>

Nothing about the agent changes between the converging and oscillating runs above — only how fast the verification signal gets back to the loop. That's "more incidents despite more passing tests," reproduced as fifteen lines of Python instead of a metaphor.

<br>

## 2 · Loop debt, quantified

`loop_debt_audit.py` simulates 500 AI-generated pull requests against a hidden ground truth, then compares a self-grading loop (the generator also grades its own tests) against an independent evaluator.

<p align="center">
  <img src="loop_debt.png" alt="Bar chart: ground truth 64.2%, self-graded 80.6%, independently graded 62.8%" width="560">
</p>

```
Actually correct (truth):        321 (64.2%)
Self-graded 'green' count:       403 (80.6%)   → loop debt vs. truth: +16.4%
Independently graded 'green':    314 (62.8%)   → loop debt vs. truth: -1.4%
```

Sixteen points of false confidence, and it never shows up on a dashboard — a dashboard only ever plots the pass rate, never the gap between the pass rate and the truth. That gap is **loop debt**: a verification loop that's green and wrong at the same time, compounding quietly until it becomes an incident.

<br>

## Why this exists

"Loop engineering" is a real, already-named term — coined in writing by [Addy Osmani](https://addyosmani.com/blog/loop-engineering/) in June 2026, building on public statements from Boris Cherny (Claude Code, Anthropic) and Peter Steinberger. Their framing covers the *architecture* of a loop well: discovery, handoff, verification, persistence, scheduling — and the importance of keeping the generator and the evaluator separate.

What's missing is a way to reason about *why* a loop that looks architecturally correct still goes unstable in production. That's what these two scripts are for.

<br>

## Extending this

- Swap the synthetic `LoopConfig` traces in `loop_sim.py` for a real signal — CI pass rate or review-cycle time pulled from your own repo's history.
- Replace the synthetic ground truth in `loop_debt_audit.py` with a mutation-testing score, so "actually correct" is measured, not assumed.
- Add a script that sweeps gain/latency pairs and plots the stability boundary directly, instead of eyeballing four traces.

<br>

## References

- Osmani, A. — [Loop Engineering](https://addyosmani.com/blog/loop-engineering/), June 2026
- Willison, S. — [Designing agentic loops](https://simonwillison.net/2025/Sep/30/designing-agentic-loops/), September 2025
- Yao, S. et al. — [ReAct: Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629), ICLR 2023
- Shinn, N. et al. — [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/abs/2303.11366), NeurIPS 2023
- Karpathy, A. — [Software 2.0](https://karpathy.medium.com/software-2-0-a64152b37c35), 2017, and his 2026 Software 3.0 talk at Sequoia Ascent

<br>

## License

[MIT](LICENSE)
