# Case study 7 · Mobile checkout experiment

> Figures in this document are computed from the warehouse when the file is
> generated, not typed by hand. Data is synthetic. Independent portfolio project.

## Why an experiment

Case study 2 localised the conversion bottleneck to mobile checkout. Case study 6 showed
the limit of observational evidence. This is the controlled test that case study 2 called
for, and it is the only analysis in this project that can support a causal claim.

## Design

| | |
|---|---|
| Hypothesis | A single-page mobile checkout raises checkout completion against the current multi-step flow. |
| Primary metric | checkout completion rate, purchases divided by sessions reaching checkout |
| Secondary metrics | average order value, support tickets per order |
| Guardrail | average order value must not fall by more than 2% |
| Randomisation | 1:1 at session level, seeded, among mobile sessions reaching checkout in the final two months |
| Significance level | 0.05 |
| Minimum detectable effect | 4.0 percentage points |
| Required sample per arm | 2,452 |

The minimum detectable effect is set by the business, not by the statistics. It is the
smallest improvement that would justify the engineering cost of shipping the change. Fixing
it in advance is what stops a statistically significant but commercially irrelevant result
from being presented as a win.

## Result

| Arm | n | Conversions | Rate |
|---|---|---|---|
| Control | 851 | 386 | 45.36% |
| Treatment | 830 | 452 | 54.46% |

- Absolute lift: **9.10 percentage points**
- Relative lift: **20.1%**
- 95% confidence interval: **4.34 to 13.86** points
- z = 3.73, p = 0.000191
- Statistically significant: **True**
- Practically significant (whole interval clears the MDE): **True**
- Reached planned sample: **False**

## Recommendation

Ship. The effect is statistically significant and the lower bound of the confidence interval still clears the minimum detectable effect the business set, so the decision does not rest on the point estimate alone. Caveat: the test reached significance on 830 per arm against a planned 2,452. Stopping early or running small and significant tends to overstate the effect, so plan the rollout against the lower bound of 4.3 points, not the 9.1 point point estimate.

## Why the confidence interval matters more than the point estimate

The point estimate is the single most likely value, but a rollout plan built on it is a
plan with no margin. The lower bound is the pessimistic case the business case should
survive. Where a test reaches significance below its planned sample size, the point
estimate is additionally subject to the winner's curse: among underpowered tests, the ones
that reach significance are disproportionately those where noise happened to favour the
treatment. Planning against the lower bound handles both problems at once.

## Assumptions

- Sessions are independent; a returning visitor in both arms would violate this.
- No novelty effect; the test ran long enough for behaviour to settle.
- The treatment effect is simulated, so this demonstrates the method, not a real result.
- Normal approximation to the binomial, valid at these sample sizes.

## Limitations

- Session-level randomisation, so a returning user can appear in both arms. User-level
  randomisation would be cleaner and is the standard fix.
- One primary metric and a short window; no long-run effect on repeat purchase is measured.
- The treatment effect is simulated. This demonstrates the method and the reasoning, not a
  real product result.
