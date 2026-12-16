# Delivered, but not accepted

**A study of message availability with AUTOSAR SecOC on CAN** · Yunfan Zhang · MSc research, Chalmers University of Technology

[中文导览](中文导览.md) · [Download the interactive explorer](https://github.com/44sunsetsf/secoc-availability/releases/latest/download/explorer.html) · [Inspect the data](data/cells.csv) · [Check the analysis](verify.py)

A controller is online again. Frames arrive. When does the application actually get a message it can trust?

This repository measures the gap between **delivery** and **acceptance** in a public-data simulation. In one 5 ms stream, the median baseline outage was 5.33 ms and the longest observed outage was 955.35 ms. The same median can hide very different tails.

![Fraction of paired runs with a longer accepted-message gap](overview.svg)

## A two-minute tour

1. Download [explorer.html](explorer.html) and open it locally. It embeds all 2,046 configuration summaries and makes no network requests.
2. Start with **SAE_A0 · A1 · 10 periods**. The baseline maximum exceeds the 50 ms budget. Compare median, 95th percentile and maximum, then try five periods.
3. Switch between **A3** and **A3+adv**. Both involve repeated unavailability. The difference is whether the sender's counter advances during that interval.

In the frozen-counter A3 case, all 2,016 paired traces have identical longest delivery and acceptance gaps. In the advancing case, 1,095 have a longer acceptance gap. This distinction prevents ordinary waiting time from being counted as authentication delay.

## What was measured

- **RQ2.** Four disruption classes, six variants, 14 periodic messages, three load settings and 48 timings per setting. The grid contains 294,624 simulation runs, including baseline and configuration alternatives. A frame-size alternative was evaluated only where applicable.
- **Paired comparison.** On each of the 12,096 baseline traces, compute the longest interruption twice, using delivery and acceptance as endpoints. A gap begins at the first unavailable release and ends at the next qualifying delivery. Its value is zero if no release is unavailable. The two maxima may refer to different episodes. This is an offline trace comparison, with no change in traffic or controller behaviour.
- **Model check.** Of 600 comparisons, 476 stayed within the calculated upper estimate. The largest overshoot was 0.772 ms. All 600 were covered with 2 ms tolerance. The model was refined on this set, so this check cannot establish a universal bound.
- **RQ3 pilot.** Can a small language model classify consequences, severity and a candidate's budget fit using examples from other periods? Results are mixed. See the [experiment](pilot.py) and [predictions](data/pilot.csv).

| Correct out of 24 | Majority prior | Model alone | With other periods | Balanced accuracy, alone → context |
|---|---:|---:|---:|---:|
| More than five messages lost | 8 | 7 | 8 | 32.1% → 35.7% |
| Severity band | 14 | 2 | 6 | 33.3% → 14.3% |
| Candidate meets budget | 3 | 15 | 13 | 56.7% → 63.3% |

**Look at the errors.** On the candidate question the model alone incorrectly passed 6 of 9 failing cases and missed 3 of 15 passing cases. With examples, it passed zero failing cases but missed 11 passing cases. A stricter pattern of answers can lower raw accuracy while improving balanced accuracy.

Each case takes the maximum across messages of one period and one scenario. The model chooses a letter by its next-token score. The pilot has 24 cases, three questions and two conditions, giving 144 predictions. For a held-out period, examples use only the three other periods in the same scenario. The prior uses all training scenarios. Severity here is a local ratio band, separate from the CVSS calculation. This small, fixed-choice experiment does not measure free-text quality or engineer usefulness.

### Two robustness checks

**Change the answer letters.** I repeated all 144 predictions with the letters reversed in the options and examples, decoding back to the original meanings. **58 of 144 answers changed**, including 20 of the 24 candidate decisions with examples. The candidate results then tied at 15/24. This sensitivity limits any claim about the benefit of context. Run `python3 pilot.py --reverse` to rescore or add `--infer` to rerun inference with the cached model.

**Vary the reply delay.** A separate restart study added 3,888 observations. Across nine settings, the largest observed interruption with immediate on-demand synchronisation ranged from 11.08 to 11.09 periods. At a 50 ms reply delay the range was 21.07–21.13 periods, slightly above periodic synchronisation every 50 ms (20.07–20.08). Several settings change assumptions irrelevant to restart, so these are correlated checks, not nine independent replications.

## Reproduce from the measurements

Python 3.11+ with its standard library is enough for the recorded analysis. Run from the repository root.

```bash
python3 verify.py
python3 -m unittest -v
python3 explore.py
```

The first command verifies the data hashes, recomputes timing summaries and paired differences, checks analytical coverage and rescores the saved predictions. The third rebuilds the offline page and chart. The simulation engine and hardware interfaces are outside this release.

Optional inference uses a locally cached [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/7ae557604adf67be50417f59c2c2f167def9a775) snapshot. The recorded CPU run used Python 3.11, torch 2.5.1 and transformers 4.48.3. Run `python3 pilot.py --infer` in a scratch copy. It replaces the recorded predictions there. No model weights are distributed.

## Reading the files

| File in [data](data/) | Contents |
|---|---|
| observations.csv.gz | All simulated timing measurements. Match by target, scenario and sample. Samples 0–47, 48–95 and 96–143 are the three nominal load settings, approximately 34%, 60%, 90% in the baseline. |
| cells.csv | 144 runs per cell. P95 uses nearest rank. Lost counts and durations are separate maxima. Improved and worse count paired comparisons against baseline. |
| paired.csv | Both baseline endpoints, their difference in milliseconds and the count of rejected messages in the observation window. |
| comparison.csv, model_audit.csv | Formula comparison data and per-scenario error summaries. A4 has no binary branch decision. |
| sensitivity.csv.gz | 54,432 observations spanning nine modelling assumptions (Chinese labels). Each loss count is checked against its three components. This separate grid excludes C5. |
| budget_corrections.csv | 18 changed selections after testing budgets in milliseconds before rounding, including 3 pooled and 15 load-specific decisions. |
| score_assumptions.csv | Sensitivity of 252 baseline scores to mapping assumptions for budgets of 2, 5 and 10 periods. These scores use research assumptions and are not official vulnerability ratings. |
| pilot.csv | Prompt hashes, held-out periods, answers and labels. |
| reversed.csv | Same tasks with reversed answer letters. Predictions are decoded to the original letters. |
| restart_check.csv | Matched A4 measurements in ms. Three targets, two loads and 24 timings for each setting. C3 values come from the earlier sensitivity run. |
| manifest.csv | SHA-256 digests of the measurement files. |

**Scope.** The traffic is synthetic, based on the modified SAE set from [CANASTA](https://doi.org/10.1109/TVT.2023.3258746), with assumed timing and freshness parameters. Sample maxima depend on the grid. A timing improvement can come at a cost in frame size, verification work or integrity margin. A budget pass alone is insufficient to recommend a deployment. There are no vehicle measurements, company data or production claims here.
