# The Bell Wharf | Living economy proposal

A bell rings over the Market Hall. Four teams have filled the brick yards, but nobody is winding rope. A carter can sell bricks now, divert fibre to a rope walk for the next order, or keep the bricks for the stage delivery. The board shows the guaranteed proceeds for the selected load, the next bell, shortage by good, exact order requirements and the time left. Rival inventories and the world seed stay private.

## Scope and clocks

Opt-in wider-world feature under [Depth](../decisions/depth.md), [Progress](../decisions/progress.md) and [the project map](../plan/MAP.md). One shared main-world book for a fixed roster of four or five teams of one to four. Away teams keep their seats. No pooling across unrelated raid worlds or resetting a seat by rejoining. One server owns the book. World coordinates facts from factory, progress and the transfer ledger through their owners. Progress owns prices, orders and coins. Clients display server quotes and send intentions. No new crate dependencies or allocated interface numbers here.

All times are simulated. At 20 steps/s a 60-minute bell interval is H = 72,000 ticks. Interval h contains [hH,(h+1)H). Keep the existing special-resource shop, including barrel forms, stage gates and per-team per-item caps. Advance its saved day only on a strictly greater tick / TICKS_PER_DAY (24 hours, independent of the 48-minute sun cycle). Keep stage payments, guild clocks and migration compensation outside price discovery. No required trade, expedition or raid on the roughly 100-hour path.

All tuning below is proposed content data. Use checked signed 128-bit intermediates, mathematical floor division //, ceil(a/b) = -((-a)//b), clamp(lo,hi,x) inclusive and checked conversion to stored widths (u64 coins and ticks). Refuse a whole transaction on overflow. Percentages use 100 as unity. Traverse by stable numeric IDs, ascending unless specified.

## What the wharf pays

For each listed good i, V is its existing positive item value, Q its normal hourly output per team. Start index P at 100. For team t count M units of completed machine output, including units consumed downstream, and S units permanently surrendered to ordinary Hall sales or ordinary orders. Never count movement, refunds, player swaps, event cargo or hand work as machine completions. A machine feeding an event still counts its actual output once. Clip counters at 2Q for pricing only. At the bell compute separately for each good

    load[t] = (100 * (min(M,2Q) + min(S,2Q))) // (2Q)
    L = sum(load) // roster_size
    target = clamp(low, high, 100 + ((100-L)*response)//100)
    Pnext = P + clamp(-step, step, target-P)

With low/high = 60/140, response 40 and step 10, balanced flow settles at par, empty yards recover in four bells from par and even a cartel cannot push a quote through the floor. A single seat moving from zero to maximum can change the four-team target by at most 20 points. Publishing the next quote only after the bell removes last-seller priority. Holding Q back while still making Q leaves half the signal.

**Selling.** Validate reach, ownership, amounts and space with the existing bag or belt path. Combine duplicate rows. Unlisted positive goods use P = 100 and no premium. Zero-value goods stay unsellable. For listed goods only the first min(Q, machine units made so far this hour) units sold this hour may earn above par. For a sale of n after x spot units, k = min(n,max(0,min(Q,M)-x)). Gross hundredths of a coin are

    G = V * (n * min(100,P) + k * max(0,P-100))

Orders use their own terms below. Apply one team-wide hourly allowance across every spot item and ordinary order, in command order. With g gross hundredths already booked, B = 100 * fullCoins and tail = 20,

    F(g) = min(g,B) + (max(0,g-B)*tail)//100
    credit = (F(g+G)-F(g)+dust)//100
    dust' = (F(g+G)-F(g)+dust)%100

Carry dust across bells. Reset g, x, M and S each bell. Display the marginal credit before confirmation, including a belt's remaining full-rate allowance. A 20,000-coin gross hour pays 8,000 at fullCoins = 5,000. Surplus always retains marginal value, but five times the factory cannot buy five times the scarce imports. Coins earn no interest and buy no stage skips, exclusive machinery or victory credit. No shared stock for a leader to corner. Voluntary regional barter transfers existing goods atomically without minting coins or moving S.

Require the shop ask to exceed the best immediate resale including barrel unpacking. At content validation, require positive rational accounting weights per item such that shop asks exceed weights, maximum spot bids are at most weights and every pure conversion loop (including recycling, by-products and best guild yields) has total output weight at most input weight for recipes reachable solely from shop goods. Check by integer cross-products using supplied weights. Reject unsafe listings or remove the offending shop route before enabling. New local inputs and finite order bonuses are separate sources of value.

## Orders that change the factory

Each bell, post one private writ per seat. No bidding race. Filter to listed goods with an unlocked machine chain, accessible inputs on the current map or through guaranteed shop allowances, and no completion for that good in the previous cooldown bells. Require a content witness for the hardest load at the relevant stage (machines, inputs, force, haul time and no optional blueprint). Skip infeasible rows. No candidates means a quiet bell.

Rank by descending tuple (Pnext, previous L below 100 as a boolean, -previous L), breaking ties by ascending item ID. At start use P = 100 and L = 100. If a candidate family has never had a machine finish output for this seat, take the highest ranked such candidate first. Otherwise take the highest ranked overall. Family history is permanent across dismantling. Reveal the chosen chain, missing machines, recipes and minimum rates. A new line gets first access to a scarce reward, with no recurring inactivity bonus.

Let s be one-based stage order, w lifetime ordinary completions, a the stage's high-water team delivery percentage (30/55/80/100 from existing data). Snapshot at posting except for growth. Default terms are

    d = min(maxRank, s-1 + w//winsPerRank)
    N = ceil(Q * a * (baseLoad + d*loadStep) / 10000)
    first = ceil(N/2)
    rate = P_at_post + bonus + rankBonus*d
    G_order = N * V * rate

Accept once in the first H/4 ticks. No replacement for declining, cancelling or failing. Deliver first units in [accept,hH+H/2), the remaining N-first in [hH+H/2,(h+1)H). Each half requires its own post-acceptance machine output. Count eligible completions in that half, cap at the maximum four-person requirement, decrement available evidence on delivery and clear at midpoint. Evidence measures throughput, goods remain fungible. Consume actual goods at the Hall too. To prevent a single completion qualifying twice, reserve that item's output for the active writ while open, excluding those completions from spot premium capacity (use a separate nonreserved M for k). No overlapping event writ for the same item on that seat.

Growth immediately raises N using the new a. In the second half keep the closed tranche, add all extra to the remainder. Shrinkage waits for the next stage. Each partial contribution is final, all or nothing per call, bounded by evidence and outstanding tranche. Warn that missing a cutoff forfeits contributions. No escrow warehouse. S rises when goods leave. Settle the entire order once on the final delivery through F, increment w and stamp cooldown. Freeze terms after success.

Every completion also issues one physical crate at the Hall. Choose the first unlocked rare maintenance part in content order. Every plansEvery-th success substitutes the first unknown stage-legal alternate drawing, falling back to the part. On bells where (h+1) mod findEvery = 0, offer an optional rider requiring one designated freight seal extracted since acceptance on a 2 × 2 km map. Elect at acceptance. Consume it with final delivery for one extra part or waive it without losing base pay. Use the existing round, bag loss and checked return path. Never count the seal while away. Crates travel as ordinary at-risk cargo until unpacked at home, learned drawings stay safe. Limit one drawing redemption per seat per plansEvery bells, excess crates give the part. No required unlocks in this pool.

**Workshop example.** At stage two with four members, w = 0 and Q = 200 gear cases, baseLoad = 50 and loadStep = 25 give d = 1 and N = 150. At P = 110, bonus = 30 and rankBonus = 10 the gross is 150 × 39 × 150 / 100 = 8,775 coins, net 5,755 with an empty allowance. Each half needs 75 cases. At two per 30 seconds, 38 cycles per half leave one spare each half. Feed 152 gear pairs, 152 bronze bearings, 228 steel plates and 76 leather belts over both halves. Waiting until minute 15 to accept leaves only 30 first-half cycles on one workshop. Build a parallel branch or sign earlier.

## Rare calls from beyond the walls

At each bell h ≥ warmup, if enabled, no pending or active call and h ≥ nextEligible, take independent uniform draws from ff-base's deterministic stream addressed by (world seed, economy domain, h, draw purpose). For a bound b reject u32 words ≥ (2^32//b)*b, return word mod b. On zero out of odds, select a row uniformly in listed order. Announce now by distant sound and board, play its local sound while active. Start at h+notice, end one bell later, nextEligible = end+rest. With odds 500 the chance in 100 eligible bells is 1−(499/500)^100, about 18%. No pity timer, wall clock or client draw.

| Call | Extra demand for each seat | What changes in play |
|---|---|---|
| Great fair | Rope for tent rigging | A procession unfurls the completed awnings |
| Plague | Bricks for isolation hearths | Beacon fires mark the cordon and raids pause |
| Siege | Planks for field bridges | A scaffold rises outside the walls, no attack on bases |

For plague, the raid owner blocks overlapping sign-ups and calls off overlapping bookings without loss. At onset pause any live affected encounter, freezing its timers and transfers until resume, with safe return under the raid owner's cancellation rule if its booked window ends. Never extend consent or allow an ambush outside sign-up. Extraction rounds continue.

At announcement reserve the row's good for the active bell by excluding it from that bell's ordinary selection. Offer every eligible team an independent extra order for ceil(Q * a * eventLoad / 10000) units, same two halves, growth and evidence rules. No other demand change. This adds exactly that much buyer capacity without increasing the reusable cash quote. Event deliveries give no S, g, w, cooldown, ordinary crate or coins. The normal output signal still applies.

The reward is a complete limited festival set (banner, wagon skin, animated Hall façade and a permanent illuminated entry in the team's chronicle). Even a visitor who witnesses the spectacle at the Hall gets the commemorative seal design once. During the active bell each extraction map has a marked courier cache, one claim per seat across instances. Return its unique bulky token in the bag via the ledger to add a gilded variant once per seat and event. A valid cache pickup may finish its round after closing. These are proposed account-free world cosmetics, unsellable, unsalvageable, no collision, light, camouflage, stats, recipes, score or delivery credit. A whole collection in one hour is the jackpot. Even sweeping every prize cannot satisfy one victory requirement. Production diversion and the universal raid pause can still affect tactics. Disabling events removes the entire overlay.

## Proposed content contract

Author under `content/source/`, generate into `content/data/` through the existing pipeline. This document supplies a JSON Schema (2020-12) and a small tuning fixture. Goods rows are [item, family, Q], calls are [kind, item]. Family is an economic grouping. Reward pools and feasibility witnesses are content dependencies, resolved against stage tables before enabling.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "additionalProperties": false,
  "required": [ "bellMinutes", "low", "high", "response", "step", "fullCoins", "tail", "cooldown", "maxRank", "winsPerRank", "baseLoad", "loadStep", "bonus", "rankBonus", "plansEvery", "findEvery", "eventLoad", "warmup", "odds", "notice", "rest", "events", "goods", "calls" ],
  "properties": {
    "bellMinutes": {"$ref":"#/$defs/n"},
    "low": {"$ref":"#/$defs/n"},
    "high": {"$ref":"#/$defs/n"},
    "response": {"$ref":"#/$defs/n"},
    "step": {"$ref":"#/$defs/n"},
    "fullCoins": {"$ref":"#/$defs/n"},
    "tail": {"$ref":"#/$defs/n"},
    "cooldown": {"$ref":"#/$defs/n"},
    "maxRank": {"$ref":"#/$defs/n"},
    "winsPerRank": {"$ref":"#/$defs/n"},
    "baseLoad": {"$ref":"#/$defs/n"},
    "loadStep": {"$ref":"#/$defs/n"},
    "bonus": {"$ref":"#/$defs/n"},
    "rankBonus": {"$ref":"#/$defs/n"},
    "plansEvery": {"$ref":"#/$defs/n"},
    "findEvery": {"$ref":"#/$defs/n"},
    "eventLoad": {"$ref":"#/$defs/n"},
    "warmup": {"$ref":"#/$defs/n"},
    "odds": {"$ref":"#/$defs/n"},
    "notice": {"$ref":"#/$defs/n"},
    "rest": {"$ref":"#/$defs/n"},
    "events": {
      "type": "boolean"
    },
    "goods": {
      "type": "array",
      "minItems": 1,
      "maxItems": 512,
      "uniqueItems": true,
      "items": {
        "type": "array",
        "minItems": 3,
        "prefixItems": [
          {"$ref":"#/$defs/id"},
          {"$ref":"#/$defs/id"},
          {"$ref":"#/$defs/n"}
        ],
        "items": false
      }
    },
    "calls": {
      "type": "array",
      "minItems": 3,
      "maxItems": 3,
      "uniqueItems": true,
      "items": {
        "type": "array",
        "minItems": 2,
        "prefixItems": [
          {
            "enum": [ "fair", "plague", "siege" ]
          },
          {"$ref":"#/$defs/id"}
        ],
        "items": false
      }
    }
  },
  "$defs": {
    "n": {
      "type": "integer",
      "minimum": 1,
      "maximum": 1000000
    },
    "id": {
      "type": "string",
      "pattern": "^[a-z][a-z0-9_]{0,62}$"
    }
  }
}
```

Example with four listings and all three calls

```json
{
  "bellMinutes": 60,
  "low": 60,
  "high": 140,
  "response": 40,
  "step": 10,
  "fullCoins": 5000,
  "tail": 20,
  "cooldown": 2,
  "maxRank": 2,
  "winsPerRank": 3,
  "baseLoad": 50,
  "loadStep": 25,
  "bonus": 30,
  "rankBonus": 10,
  "plansEvery": 3,
  "findEvery": 4,
  "eventLoad": 150,
  "warmup": 4,
  "odds": 500,
  "notice": 2,
  "rest": 100,
  "events": true,
  "goods": [
    ["brick","kiln",700],
    ["plank","saw",400],
    ["rope","cordage",200],
    ["gearbox","assembly",200]
  ],
  "calls": [
    ["fair","rope"],
    ["plague","brick"],
    ["siege","plank"]
  ]
}
```

Both content readers must reject duplicate keys, duplicate item IDs or event kinds, unresolved references, absent reward pools, unsafe conversions, infeasible stage loads and limits outside 1 ≤ low ≤ 100 ≤ high ≤ 200, response ≤ 100, step ≤ 100, tail < 100 and H divisible by four. Require N ≥ 2 even solo. Validate all derived maxima against storage and command throughput. Example invalid goods row `["rope","cordage",0]` would give a zero divisor. A second rope row with a different Q also fails semantic validation.

## Authoritative update

```text
initialize tick zero with par quotes and post initial offers
for each world tick t in increasing order:
    if t > 0 and t % (H/2) == 0:
        bring participating sites through t-1; drain completions by original tick
        expire missed tranches; clear closed evidence
        if t % H == 0:
            end expired event; notify raid owner
            compute all L and next quotes from frozen counters
            reset hourly counters; retain dust and histories
            activate scheduled call, then check future announcement
            post event and regular offers from one common snapshot
    for command in authoritative log order:
        reject stale bell, duplicate request or wrong seat
        refresh touched sites; apply membership growth before payment
        validate ownership, reach, phase, stock, evidence, quota and room
        atomically debit goods, update counts, pay and record receipt or refuse
    run fixed factory step; record committed output once by site and batch
    route automatic sales in site, port, item order through same settlement
    persist due transfers and include economy state in canonical world hash
```

The phase guard above applies to economy requests. Commands at a boundary see the new terms. A completion during t first helps manual delivery at t+1. Advance delayed sites before reading their counters, including sites feeding automatic sales. Never credit a delayed batch at wake time. Use existing inter-system letters with at least one tick of delay for cross-owner effects, scheduling plague transitions in advance. No scanning bags or simulating belts twice. Pricing costs O(teams × listings) per bell, with bounded per-seat candidate sorting.

Save the ruleset version, content fingerprint, bell and half, roster, P, L, all counters including reserved output, dust, high-water size, histories, outstanding writ terms, receipts, pending calls, nextEligible, claim bits and in-flight ledger IDs. Resume at the next unprocessed tick. Old saves and replays default to legacy rules. Pin terms for open orders through updates. If a requirement disappears, cancel once and compensate submitted units at saved base value without S or bonuses, preserving learned rewards. Any future command, save or protocol changes require owner review, versioning and reserved numbers per [interfaces](../plan/INTERFACES.md).

## Ten simulated hours at the wharf

Use the fixture, four full stage-one teams A through D, zero opening coins and dust, no purchases. Start with brick and plank families already tried and rope unseen, so rope wins the opening writ. All decline subsequent ordinary offers. Isolate the rope book (V = 4, Q = 200). Each cell under a team gives made/surrendered. Coins are in A, B, C, D order. Sales occur after production. Hour 1 means h = 0.

| Hour | A | B | C | D | L | Target | P open → close | Coins earned |
|---|---|---|---|---|---:|---:|---|---|
| 1 | 200/200 | 200/200 | 200/200 | 200/200 | 100 | 100 | 100 → 100 | 920, 800, 800, 800 |
| 2 | 400/400 | 400/400 | 200/200 | 200/200 | 150 | 80 | 100 → 90 | 1600, 1600, 800, 800 |
| 3 | 400/400 | 400/400 | 400/400 | 400/400 | 200 | 60 | 90 → 80 | 1440, 1440, 1440, 1440 |
| 4 | 400/400 | 400/400 | 400/400 | 400/400 | 200 | 60 | 80 → 70 | 1280, 1280, 1280, 1280 |
| 5 | 400/0 | 0/0 | 0/0 | 0/0 | 25 | 130 | 70 → 80 | 0, 0, 0, 0 |
| 6 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 140 | 80 → 90 | 0, 0, 0, 0 |
| 7 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 140 | 90 → 100 | 0, 0, 0, 0 |
| 8 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 140 | 100 → 110 | 0, 0, 0, 0 |
| 9 | 0/0 | 0/0 | 0/0 | 0/0 | 0 | 140 | 110 → 120 | 0, 0, 0, 0 |
| 10 | 200/600 | 200/200 | 0/0 | 0/0 | 62 | 115 | 120 → 115 | 2560, 960, 0, 0 |

- A signs immediately, makes 50 rope in each half for the writ (25 bench cycles and 150 linen thread per half), then sells 100 loose. A earns 100 × 4 × 130 // 100 + 400 = 920 and a crate. B through D sell loose only.
- By hour 5, A stores 400. Its production alone contributes load 100. At h = 4 assume the first eligible draw hits plague. Two bells of warning let C route wet bricks and charcoal to a kiln.
- In hour 7 C alone signs for 1,050 bricks. Each half takes 75 cycles of eight wet bricks and one charcoal, 600 seconds of kiln time. C delivers 525 twice, earns the collection and no coins. Brick M = 1,050 and S = 0 for C, hence load 75 and world L = 18 with the other kilns idle. The plague ends at tick 504,000.
- In hour 10 A gets 200 × 4 × 120 // 100 + 400 × 4 = 2,560. Only 400 sales enter A's load, giving 150. B contributes 100, hence L = 250 // 4 = 62. The stockpile cleared at par. Selling it in hour 5 would have earned 1,120 then, so waiting earned 480 extra before storage and theft costs. Hoarding can avoid a discount but cannot multiply the shortage premium.
- Closing balances are **7,800 / 6,080 / 4,320 / 4,320**. Total 22,520 coins. No hourly allowance was exhausted. The leading team still has exactly the same stage-one import limit as each rival.

## Eight likely exploits and responses

| # | Attempt | Response and residual cost |
|---|---|---|
| 1 | Starve a market, unload years of stock | Production still registers. Only Q fresh nonreserved units can lift spot revenue above par. Waiting ties up physical stock. |
| 2 | Flood a rival's specialty with sacrificial factories | Clip each seat's two signals, bound the target and slew. Even sustained dumping leaves a floor. |
| 3 | Pass a stack between allies, relabel loot or repeatedly dismantle | Only committed machine batches and irreversible Hall sinks count. No credit for custody changes or construction refunds. |
| 4 | Buy, unbarrel, recycle and resell for infinite money | Validate conversion weights across all joint outputs and reject profitable closed routes. Keep import limits monotone across rollback. |
| 5 | Split loads, add stalls or rotate sellers to evade diminishing returns | Cumulative F and persistent fractional dust belong to the seat, across players, items, belts and orders. |
| 6 | Kick members before signing, rejoin to rush a solo load | Stage high-water share and immediate growth apply even mid-writ. Rejoining never redraws a board. |
| 7 | Fill both halves from a warehouse or hide goods in a cancellable order | Require separate fresh throughput, atomic final contributions and no voluntary refunds. A missed half costs real cargo. |
| 8 | Reload an event, duplicate a cache on another map or replay a payout | Seeded bell draws, durable claim keys and single-owner ledger receipts survive reconnect. Never grant from a client pickup report. |

## Twelve automated acceptance tests to implement

1. **Content gate.** Feed both readers the fixture with valid dependency tables, then zero Q, a duplicate ID, a missing event good and a profitable barrel cycle. Expect identical acceptance only for the valid case.
2. **Pressure bounds.** From par run five bells at M = S = 2Q everywhere, then eight empty. Assert 90, 80, 70, 60, 60 then steps of ten to 140. Repeat with huge counters.
3. **Fifth seat.** One saturated team and four empty give L = 40, target 124, Pnext = 110. Disconnect the saturated team after delivery. Expect identical results.
4. **Stock release.** Replay hour 10 from its opening state. Assert A receives 2,560, L = 62 and next P = 115. With no fresh A output pay A 2,400.
5. **Split invariance.** Partition the same 2,000,000 gross hundredths into arbitrary calls across a belt and bag. Expect 8,000 coins and zero dust. Carry 99 dust across a bell and credit one more hundredth for one coin.
6. **Shop clock.** Exhaust a special on day 1. Visit day 0, day 1 and day 2. Expect zero, zero and exactly one restored allowance. Crossing a daylight boundary alone restores nothing.
7. **Line choice.** Give an unseen reachable rope family P = 90 and a tried brick family P = 140. Expect rope. Mark rope tried and expect brick. Remove brick's input route and expect rope. Check cooldown excludes two following bells.
8. **Growth.** At d = 0 and Q = 200 start solo with N = 30. Deliver 15 in half one. Grow to four then drop to one in half two. Require 85 further units. Reject 86 atomically.
9. **Deadline and evidence.** With 49 first-half completions and 500 stored rope reject a 50-unit contribution. Deliver 49 then miss cutoff by one tick. Expect no refund, crate or second-half carry. Reject acceptance exactly at H/4.
10. **Gear case settlement.** Replay the 150-case example. Force a full reward destination before final commit and verify no debit. Retry with space, then duplicate the receipt. Expect exactly 5,755 coins, one crate and one win.
11. **Event isolation.** Inject bounded draw results for each row and a miss. Check notice, active duration, rest, plague-only raid freeze, zero victory credit and one cache return despite two instances. Disabled events leave the ordinary replay unchanged.
12. **Replay and conservation.** Replay the ten-hour trace eagerly and with delayed sites, save/load at both sides of each half boundary and compare canonical hashes at matched ticks. Assert the closing wallets, zero remaining rope, one regular crate and one event set. Repeat a removed-item migration twice and assert compensation once.

These are proposed tests. Before rollout, measure actual line build time, order abandonment by team size, share of sales at the floor and stage completion times with and without events. Tune the content tables against the existing playtime target.
