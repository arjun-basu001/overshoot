"""
loop_sim.py

A minimal control-theory simulation of an AI development loop.

Model:
  - `quality` is a scalar in [0, 1] representing how close the codebase
    is to a correct, spec-conformant state. 1.0 = fully correct.
  - Each tick, an agent (the "actuator") looks at the *last verification
    reading it has* and pushes quality toward the target proportional to
    a gain constant `k`. This is a textbook proportional controller.
  - The verification step (tests, review, CI) is not instant. It reports
    the true quality from `latency` ticks ago, not the current one.

This is deliberately the simplest possible model -- a first-order
proportional controller with pure time delay -- because that's already
enough to reproduce the failure mode teams are hitting in production:
push the gain up (agents generate bigger diffs, faster) without also
shortening the latency (how fast verification reports back), and the
loop stops converging and starts oscillating.

Run:
    python3 loop_sim.py

Outputs loop_stability.png with four traces at different gain/latency
combinations, and prints a stability verdict for each.
"""

from dataclasses import dataclass
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


@dataclass
class LoopConfig:
    label: str
    gain: float          # how aggressively the agent corrects per tick
    latency: int          # ticks between an action and its verification landing
    steps: int = 60
    target: float = 1.0
    start: float = 0.2


def simulate(cfg: LoopConfig):
    """Run a delayed proportional-control loop and return the quality trace."""
    history = [cfg.start] * (cfg.latency + 1)  # seed buffer for the delay
    quality = cfg.start

    for _ in range(cfg.steps):
        delayed_reading = history[-cfg.latency - 1] if cfg.latency > 0 else quality
        error = cfg.target - delayed_reading
        quality = quality + cfg.gain * error
        quality = max(-3.0, min(4.0, quality))  # keep the plot bounded, not physical
        history.append(quality)

    return history[cfg.latency + 1:]


def verdict(trace, target=1.0):
    """Rough stability check: is the loop settling, oscillating, or diverging?"""
    tail = trace[-12:]
    early_spread = max(trace[:12]) - min(trace[:12])
    late_spread = max(tail) - min(tail)
    crossings = sum(
        1 for i in range(1, len(tail))
        if (tail[i] - target) * (tail[i - 1] - target) < 0
    )
    if late_spread < 0.02:
        return "CONVERGED"
    if late_spread >= early_spread and crossings >= 2:
        return "OSCILLATING (unstable, growing)"
    return "DRIFTING"


if __name__ == "__main__":
    configs = [
        LoopConfig("Slow gain, matched latency (classic TDD)", gain=0.35, latency=0),
        LoopConfig("High gain, same latency you had before AI", gain=0.9, latency=4),
        LoopConfig("High gain, latency shortened to match (loop re-engineered)", gain=0.9, latency=0),
        LoopConfig("High gain, latency doubled (loop debt accumulating)", gain=0.9, latency=8),
    ]

    plt.figure(figsize=(9, 5.5))
    for cfg in configs:
        trace = simulate(cfg)
        v = verdict(trace)
        print(f"{cfg.label:55s} gain={cfg.gain:<4} latency={cfg.latency:<3} -> {v}")
        plt.plot(trace, label=f"{cfg.label} [{v}]")

    plt.axhline(1.0, color="gray", linestyle="--", linewidth=1, label="target quality")
    plt.xlabel("loop iteration")
    plt.ylabel("codebase quality (1.0 = fully correct)")
    plt.title("Same gain, different verification latency -> converge or oscillate")
    plt.legend(fontsize=8, loc="lower right")
    plt.tight_layout()
    plt.savefig("loop_stability.png", dpi=150)
    print("\nSaved loop_stability.png")
