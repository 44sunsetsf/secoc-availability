# When can a car's message be trusted again?

**A simulation study of message availability with AUTOSAR SecOC on CAN**<br>
Yunfan Zhang · MSc thesis research, Chalmers University of Technology

[中文导览](中文导览.md) · [Interactive explorer](https://44sunsetsf.github.io/secoc-availability/explorer.html) (opens in the browser) · [Technical details](docs/details.md)

## The problem in one minute

A modern car contains dozens of small computers (ECUs) that talk to each other over a shared network called **CAN**. Many messages are repeated every few milliseconds.

To stop an attacker from faking such messages, car makers can add **SecOC**, a security standard from AUTOSAR. Each message carries a counter and a short cryptographic code (a MAC). The code is computed with a secret key, so an attacker without the key cannot forge it. The receiver accepts a message only if the code is right and the counter is newer than the last one it saw.

The counter is also where a problem hides. A CAN frame has little room, so each message carries only the last two bits of the counter, which count 0, 1, 2, 3, 0, 1, … The receiver fills in the rest from its own record.

A computer can drop off the network: an attacker can force it off with a bus-off attack, or it can simply restart. If the receiver missed only a few messages (at most three in this set-up), it can still work out the full counter. If it missed more, or lost its record in a restart, it gets the counter wrong and the code no longer checks out. It then rejects every message, genuine ones included, until a **synchronisation message** sends the full counter again.

![Schematic: messages are accepted, then nothing gets through while a computer is off the bus, then messages arrive but are rejected until a sync message puts the counters back in step and the next message is accepted](figures/how-it-works.svg)

For the software that needs the message, it is unavailable for the whole outage, not only while the computer is off the network.

## Research questions

1. **How long can a protected message stay unavailable** when a computer is knocked off the network or restarts, measured in milliseconds and in lost messages?
2. **Which configuration changes shorten that outage, and what do they cost** in security, network traffic and processing work?

These questions form the security part of an MSc thesis. Another part of the thesis checks whether automatically written defect reports describe security problems correctly, using these results as reference answers; that part is not in this repository.

## How it was studied

- **Messages:** 14 messages from a standard example set used in automotive research ([CANASTA](https://doi.org/10.1109/TVT.2023.3258746), IEEE Transactions on Vehicular Technology, 2023). They are repeated every 5, 10, 100 or 1,000 ms.
- **Scenarios:** six ways a computer can lose contact. The receiver or the sender is knocked off once, the sender is knocked off repeatedly, or the receiver restarts. For the sender there are two variants, because car makers choose for themselves whether its counter **pauses** or **keeps running** while it cannot send.
- **Settings:** the baseline configuration and 23 alternatives, such as sending more counter bits in each frame, synchronising more often, or synchronising on request.
- **Runs:** 14 messages × 6 scenarios × 24 settings, plus 30 variants that move the one message with a full frame to the larger CAN FD format: 2,046 combinations. Each was simulated 144 times, at three levels of network traffic and 48 start times: **294,624 runs** in total.
- **Budget:** how long an application can go without a message is not public, so it is set as a multiple of the message's period, for example 10 periods = 50 ms for a message sent every 5 ms.

## What I found

**1. Back on the network is not the same as back in service.** In one run, a message is sent every 5 ms, the receiver is knocked off the bus and traffic is at its busiest. Counting from the first message it missed, the next message *arrived* within 20 ms at most. The next *accepted* message took up to 955 ms: for almost a second, 187 genuine messages arrived and were rejected.

**2. Whether the security check adds waiting time depends on a detail each car maker decides.** For every run with the baseline settings (2,016 per scenario: 14 messages × 144 runs), I measured the longest wait twice: until the next message arrives, and until the next message is accepted. When the sender is knocked off and its counter pauses, the security check never made the longest wait longer: 0 of 2,016 runs, both for a single knock-off and for repeated ones. When its counter keeps running, it did so in 4.2% of runs after a single knock-off and in 54% (1,095 of 2,016) after repeated ones. After the receiver was knocked off it did so in 3.8% of runs, and after a receiver restart in 87%. The small shares (3.8% and 4.2%) all come from the 5 ms messages at the busiest traffic level.

![Share of baseline runs per scenario in which the security check made the longest wait longer](figures/two-finish-lines.svg)

**3. Most problems can be fixed by configuration, but there is no single best fix.** With a budget of 10 periods, 37 of the 84 message–scenario combinations were too slow with the baseline settings (three of them by less than half a millisecond). For 32 of them, at least one tested setting brought the outage within the budget.

![For each scenario: how many messages were already within budget, brought within budget by a tested setting, or still over budget](figures/fixes.svg)

Which setting helps depends on the scenario:

| Scenario | What brought the slow messages within budget |
|---|---|
| Receiver knocked off once, or sender knocked off once with its counter running | each of these fixed all 5 slow messages: more counter bits, a few extra counter values, or sync on request answered within 10 ms |
| Sender knocked off repeatedly, counter pauses | rejoining the network at once (no wait) fixed all 8; a 1 or 5 ms wait fixed none |
| Sender knocked off repeatedly, counter keeps running | only the tested combination fixed all 8: more counter bits *and* rejoining at once |
| Receiver restarts | sync on request answered within 10 ms fixed 6 of the 11; syncing more often fixed 3 of those 6 |

Every fix has a price:

- **Extra counter values:** a forged message is slightly more likely to get through, and the receiver does more checking work.
- **More counter bits:** they take space in the frame. In the one message whose frame is already full, they shorten the MAC (at 8 bits, forgery becomes 64 times more likely) unless the message moves to a larger CAN FD frame.
- **More synchronisation:** more network traffic. Sync on request also needs the computer that sends sync messages to support it.
- **Rejoining at once:** it weakens the protection that the bus-off wait gives against a computer that is genuinely faulty.

Meeting the budget does not by itself make a setting the right choice.

**4. Some cases cannot be fixed by configuration alone.** The five fastest messages (every 5 ms) could not get through a receiver restart within 50 ms. In the simulation the restart alone takes 50 ms, so no security setting could meet that budget. The best setting, an immediate sync on request, cut the longest outage from about 1,000 ms to about 55 ms: the restart plus about one message period.

**5. A simple formula can give a quick estimate.** A short formula predicts the outage from the configuration, so it could be checked automatically from a car's configuration files. In 476 of 600 test cases the simulated outage did not exceed the formula's estimate. The largest excess was under 0.8 ms, so all 600 are covered once 2 ms of margin is allowed. The formula was adjusted using these same cases, so this is a good fit, not a guarantee.

## How far the results go

- Everything here comes from a simulation. There are no measurements from real vehicles, no company data, and no claims about any production car. A check on real hardware has not been done yet.
- The traffic is a published example set, and the security parameters follow public specifications and a typical production-style setup. Other configurations can behave differently.
- "Longest" means the longest outage seen in these runs, not a proven worst case. The share of runs says nothing about how often this would happen on the road.

## Look at it yourself

- **Interactive explorer:** [open it online](https://44sunsetsf.github.io/secoc-availability/explorer.html), or [download explorer.html](https://github.com/44sunsetsf/secoc-availability/releases/latest/download/explorer.html) to use it offline. Pick any message, scenario and budget to see every setting's outage, its cost, and whether it fits.
- **Check the numbers:** with Python 3.11 or later and no other packages, run `python3 verify.py` and `python3 -m unittest` from the repository root. The first recomputes the published summaries from the raw data; the tests check the main numbers quoted on this page against the data.
- **What is included:** the recorded simulation data and every analysis script. The simulator itself is not part of this release.
- **Data files, definitions and extra checks:** see [docs/details.md](docs/details.md).

## Words used on this page

| Term | Meaning |
|---|---|
| ECU | One of the small computers in a car |
| CAN | The shared network most of these computers use to talk to each other |
| Bus-off | A safety rule of CAN: a computer whose own transmissions keep failing switches itself off the network for a while. An attacker can trigger this on purpose by corrupting its frames |
| SecOC | AUTOSAR's standard for authenticating messages on in-car networks |
| MAC | A short code computed from the message and a secret key; without the key it cannot be forged |
| Counter (freshness value) | A number that increases with every message, so that an old message cannot be replayed |
| Synchronisation message | A message that tells receivers the full current counter value |
| Period | How often a message is sent, for example every 5 ms |
| Outage | The time during which no usable (accepted) message arrives |
| Budget | The longest outage an application can tolerate |
