# Technical details

This page is for readers who want the definitions, the data files and the extra checks behind the [overview](../README.md). All times come from a frame-level simulation of CAN with AUTOSAR SecOC Profile 3 (counter-based freshness with master–slave synchronisation). The simulation engine itself is not part of this release; the recorded measurements and every analysis step are.

## Set-up

- **Traffic.** The 14 SecOC-protected messages of the SAE benchmark set as modified in [CANASTA](https://doi.org/10.1109/TVT.2023.3258746), with a 4-byte Profile 3 footer (2 reset-flag bits, 2 counter bits and a 28-bit truncated MAC). One message of the set (B0) does not fit an 8-byte classical frame with the footer; it is sent unprotected as background traffic and is not measured. Further background traffic is added at three nominal loads of about 34%, 60% and 90%.
- **Baseline configuration.** 2 message counter bits in each frame, one synchronisation message every 1,000 ms, and the AUTOSAR CAN state manager's bus-off recovery with a 10 ms wait (1,000 ms after repeated bus-offs).
- **Scenarios.** A1: the receiver is forced into bus-off. CAN only switches a node off after its own transmissions fail, so the attacker corrupts frames that the receiving ECU sends itself (Cho & Shin attacker model). A2: the sender is forced into bus-off once. A3: the sender is forced into bus-off four times in a row. A4: the receiver restarts (50 ms boot time) and loses its freshness state: the reset and message counters go back to zero and only the trip counter is restored from non-volatile memory, so it accepts again only after the next synchronisation. For A2 and A3 the sender's counter either stays frozen while it cannot transmit or keeps advancing (`+adv`); this is a car maker's design choice.
- **Settings.** C1: 3–8 counter bits in the frame (the classical frame grows to at most 8 bytes; in SAE_C2, whose frame is already full, the MAC shrinks from 28 to 22 bits at 8 counter bits and the forgery probability rises 64-fold. C1fd moves SAE_C2 to a 12-byte CAN FD frame instead and is run only for it). C2: 1–3 extra verification attempts. C3: synchronisation every 500, 200, 100 or 50 ms. C4: recovery wait of 5, 1 or 0 ms (the longer wait scaled by the same factor). C1+C4: C1 together with zero recovery wait. C5: synchronisation on request after recovery or restart, answered after 50, 10 or 0 ms.
- **Grid.** 2,046 configurations (14 messages × 6 scenarios × 24 settings, plus 30 CAN FD variants), each run 144 times: three loads × 48 attack start times. That gives 294,624 runs.

## What is measured

- **Outage.** From the first planned release of the message that cannot be used, to the next accepted message. Each run reports its longest outage in milliseconds and the number of messages lost in it.
- **Paired comparison.** For each of the 12,096 baseline runs, the longest gap is computed twice on the same trace: once ending at the next *delivered* message and once at the next *accepted* message. The two maxima may belong to different episodes. This separates ordinary waiting for the next frame from waiting caused by rejected frames; it does not equal a re-run without SecOC.
- **Budget.** A hypothetical limit of 1–50 message periods, compared in milliseconds. A configuration meets the budget if all 144 runs do.
- **Severity score.** A research mapping modelled on CVSS v4.0: exploitability from the threat model, availability impact from how far the outage exceeds the budget. It is not an official vulnerability rating; `data/score_assumptions.csv` shows how the scores move under other mapping choices.

## Further checks

- **Formula.** The estimate is the time off the bus, plus up to one period if the receiver can bridge the missed counter values, otherwise the wait until the next synchronisation has been received. A receiver bridges at most 2^b × (1 + e) − 1 missed values, with b counter bits in the frame and e extra attempts; after a restart it always waits for synchronisation. It was compared with the simulation in 600 separate cases, not taken from the benchmark grid: A1 360 (three loads, periods of 5, 10 and 20 ms, 2 or 4 counter bits, 20 start times), A2 160, A3 40 and A4 40. The simulated value did not exceed the estimate in 476 cases; the largest excess was 0.772 ms, so all 600 are covered with 2 ms of tolerance. Parts of the formula were revised using these cases, so this is an in-sample fit and does not establish a general bound. Per-scenario errors are in `data/model_audit.csv`.
- **Paired differences per scenario.** Runs where the accepted-message gap was longer, out of 2,016 each: A1 77, A2 0, A2+adv 84, A3 0, A3+adv 1,095, A4 1,755. The largest differences were 187, 0, 199, 0, 245 and 190 periods respectively.
- **Restart and reply delay.** A separate set of 1,296 restart cases (messages SAE_A0, SAE_B2 and SAE_C2; loads of 50% and 90%; 24 start times; nine modelling variants) was run with on-demand synchronisation answered after 0, 10 or 50 ms (3,888 runs) and, for comparison, with synchronisation every 50 ms. With an immediate reply the longest outage was about 11.1 periods; with a 50 ms reply it was 21.1 periods, slightly longer than periodic synchronisation every 50 ms (20.1 periods). The nine variants are those of the sensitivity check below; several of them change assumptions unrelated to restart, so they are correlated checks, not independent replications.
- **Modelling sensitivity.** 54,432 runs repeat part of the grid under nine alternative modelling assumptions, such as a different error-flag length, an attacker that corrupts every attempt, or periodic instead of random background traffic. In every run, the number of lost messages equals the sum of messages not sent, sent but missed by the receiver, and received but rejected.
- **Budget rounding.** Comparing budgets in milliseconds instead of rounded periods changed 18 selections, all at a one-period budget (`data/budget_corrections.csv`).
- **Borderline cases at 10 periods.** Some results sit within a millisecond of the budget, so counts at exactly 10 periods depend on sub-millisecond frame timing. After a receiver restart, the three 100 ms messages exceed 1,000 ms by 0.21–0.50 ms with the baseline settings; they are among the 37 slow combinations and are the three that more frequent synchronisation fixes. Synchronisation every 50 ms misses the 100 ms budget of the three 10 ms messages after a restart by 0.59–0.87 ms.

## Files

| File in [data](../data/) | Contents |
|---|---|
| observations.csv.gz | Every simulated run. Match by target, scenario, setting and sample. Samples 0–47, 48–95 and 96–143 are the three load levels. |
| cells.csv | One row per configuration: median, 95th percentile (nearest rank) and maximum outage, most messages lost, forgery probability, MAC and frame size, runs improved or worsened against the baseline, and severity ratings at 2, 5 and 10 periods. |
| paired.csv | Both gaps of each baseline run, their difference in milliseconds and the number of rejected messages. |
| comparison.csv, model_audit.csv | Formula against simulation, case by case and per scenario. |
| restart_check.csv | The restart and reply-delay runs, in milliseconds, one column per setting. |
| sensitivity.csv.gz | The modelling-sensitivity runs. |
| score_assumptions.csv | Severity scores of the 252 baseline combinations under alternative mapping choices. |
| budget_corrections.csv | The 18 selections changed by comparing budgets in milliseconds. |
| manifest.csv | SHA-256 digests of the data files. |

## Reproduce

Python 3.11 or later, standard library only. From the repository root:

```bash
python3 verify.py          # check the digests and recompute every summary from the raw runs
python3 -m unittest -v     # check the main numbers quoted in README.md and 中文导览.md
python3 figures.py         # redraw the figures in figures/
python3 explore.py         # rebuild explorer.html
```

## Earlier versions

Release v1.1.0 also contained a small pilot in which a 0.5-billion-parameter language model answered multiple-choice questions about these cases. It was removed from this version because the model was too small for its answers to say anything about report quality; it remains in the git history.
