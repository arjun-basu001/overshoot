# Loop Engineering: Why Your AI Dev Process Is Oscillating, Not Converging

A team I know rolled out AI coding agents in January.

By March, velocity was up 40% on paper. Commits per day, PRs merged, lines shipped, all up and to the right.

By April, they had more production incidents than the previous three quarters combined. Nobody could say why. Tests were passing. Specs were detailed. Every metric they tracked said the agents were working great.

They didn't have a tooling problem. They had a control systems problem.

And most of the industry conversation happening right now about "loop engineering" isn't naming that part of it.

**A term that already exists, and what it's missing**

Worth being direct up front: "loop engineering" isn't a term I'm coining here. It's real, and it's dated.

In June 2026, Boris Cherny, who leads [Claude Code at Anthropic](https://www.anthropic.com/claude-code), said in public remarks that he'd stopped writing individual prompts and now spends his time writing the loops that write the prompts. Peter Steinberger said almost the same thing the same week. Addy Osmani then wrote [the post that gave the pattern a name](https://addyosmani.com/blog/loop-engineering/), breaking a loop into five moves: discovery, handoff, verification, persistence, scheduling.

That framing already contains one sharp insight worth crediting: [an analysis of the term's emergence](https://hyper.ai/en/papers/Loop-Engineering-IEEE) notes that letting a model grade its own output produces systematic self-praise, which is why separating the generator from the evaluator matters. Right instinct.

What none of the existing writing does yet is explain, mechanically, why a loop that's architecturally correct, generator and evaluator cleanly separated, all five moves present, can still go unstable in production.

For that you need a discipline none of these posts reach for: control theory.

**The lineage, compressed**

Systems thinking gave software a vocabulary for feedback: reinforcing loops, balancing loops, delay between cause and effect.

TDD shrank that idea to the smallest loop one developer could run solo. Write a failing test. Make it pass. Refactor. Repeat every few minutes.

Spec-Driven Development stretched the loop back out: write the contract first, generate against it, verify conformance, because the code was about to come from something other than the person who understood the intent.

Academically, this is also the lineage behind [ReAct](https://arxiv.org/abs/2210.03629), the 2022 framework where a model interleaves reasoning with tool calls and treats each observation as the input to the next round of reasoning. A thought-action-observation loop, formalized. [Reflexion](https://arxiv.org/abs/2303.11366) pushed it one step further the next year: an agent that fails a task, writes a self-critique of what went wrong, and carries that critique into its next attempt as feedback in language instead of gradient.

Every one of these, TDD included, is loop design. What period the loop runs at. What counts as a valid signal. Who, or what, sits inside it.

**Karpathy's own version of this argument**

Andrej Karpathy has quietly walked this exact arc in public, three times, without ever using the word "loop."

His [2017 essay](https://karpathy.medium.com/software-2-0-a64152b37c35) framed neural networks as a different way of writing software entirely: you don't hand-write behavior, you curate a dataset and let an optimizer find the program.

His [February 2025 tweet](https://x.com/karpathy/status/1886192184808149383) coining "vibe coding" described a mode of working where you stop reading diffs and let the agent's output stand on vibes alone, and he was explicit that this was fine for a weekend project, not a mode meant to scale.

By his 2026 Sequoia Ascent talk, he'd tightened the framing considerably: each software era automates a different thing, and the current one automates whatever a human can verify, a test suite, a game score, a proof checker. Where a cheap, reliable check exists, capability compounds fast. Where it doesn't, the model stays brittle no matter how good it otherwise is.

Same claim I'm making. Different angle.

Verification isn't a QA afterthought bolted onto generation. It's the thing that decides what an AI-native loop can and can't be trusted to do.

**The break, in control-theory terms**

TDD and SDD both assumed generation was the expensive, slow step, so they poured their design effort into that half of the loop.

AI made generation nearly free. The bottleneck didn't disappear, it moved entirely onto verification. Most teams left verification exactly the size it was when it only had to catch one engineer's mistakes a day.

That's a gain problem. In control theory, gain is how much a system amplifies its input. Push more signal through a loop sized for a smaller one, and you don't get the same result faster. You get overshoot.

I built a small proportional-controller simulation to make this concrete instead of hand-wavy: a stand-in "codebase quality" score, an agent that corrects it each tick proportional to a gain constant, and a verification signal that reports back after some number of ticks of delay.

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

Same gain, two different latencies, two different outcomes:

```
Slow gain, matched latency (classic TDD)                  gain=0.35  latency=0  -> CONVERGED
High gain, same latency you had before AI                 gain=0.9   latency=4  -> OSCILLATING (unstable, growing)
High gain, latency shortened to match (loop re-engineered) gain=0.9   latency=0  -> CONVERGED
```

Nothing about the agent changed between rows two and three. The only variable that moved was how fast the verification signal got back to the loop.

That's the whole argument, running as code instead of sitting as a metaphor. "More incidents despite more passing tests" isn't a discipline failure. It's a loop tuned for a signal speed that no longer exists.

**Loop debt, quantified**

The self-grading problem is real. I wanted a number for it, so I simulated 500 AI-generated pull requests against a hidden ground truth and compared a self-grading loop against an independent evaluator:

```
Actually correct (truth):        321 (64.2%)
Self-graded 'green' count:       403 (80.6%)   -> loop debt vs. truth: +16.4%
Independently graded 'green':    314 (62.8%)   -> loop debt vs. truth: -1.4%
```

Sixteen points of false confidence. It never shows up on a dashboard, because a dashboard only ever plots the pass rate, never the gap between the pass rate and the truth.

That gap is loop debt: a verification loop that's green and wrong at the same time, compounding for weeks before it surfaces as an incident. It's more dangerous than the technical debt it's named after, because technical debt sits there passively. Loop debt actively tells you everything's fine while the real gap widens underneath it.

**What Loop Engineering, done properly, actually requires**

Osmani's five moves are the right architecture. On top of that, three additions:

Match loop period to loop gain, deliberately, the way you'd tune a controller, not by feel. If generation speed goes up 50x, verification needs to close 50x faster, get 50x stricter, or both. Otherwise you're running a fast actuator on a slow sensor, which is the textbook recipe for the instability in the chart above.

Separate the generator from the evaluator as a hard architectural rule, not a nice-to-have. Sixteen points of inflated confidence is what you're accepting every time you let a model check its own homework.

Audit for loop debt on a cadence, the way you'd audit for security debt. Ask plainly: what is this loop actually measuring, and could a wrong answer sail through it clean. If the honest answer is "probably," that's debt, not safety.

**The actual shift**

Marc Andreessen wrote that [software was eating the world](https://www.wsj.com/articles/SB10001424053111903480904576512250915629460) in 2011, and for fifteen years he was right. Software ate retail, video, telecommunications, one industry at a time.

In February 2026, something started eating software itself, and the market took a trillion-dollar swing trying to figure out what to make of it.

Zoom into any one engineering org and you can watch the same collapse happen at loop scale. The thing eating your software isn't the AI. It's whichever loop you built, or didn't build, to decide what that AI is allowed to believe about its own work.

The senior engineering skill of the next five years isn't prompting. Cherny already told you that: his own job stopped being that a year ago.

It's deciding what a system gets to believe about itself before it ships, and building the loop that makes that belief earn its keep.

Curious how many teams calling this "AI-assisted TDD" have actually checked whether their loop gain and their verification latency still match. My guess is most haven't. What does yours look like?

---

*A runnable demo, the gain/latency simulator and the loop-debt audit above, both under 100 lines, no API key required, is linked alongside this piece.*
