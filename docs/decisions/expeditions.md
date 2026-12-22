# Decisions: rounds on an extraction map

All numbers are starting values in `content/source/expeditions.json`. Nobody has played them.

- 2026-12-22: A round lasts 25 minutes, up to 12 players take part, and nobody comes in later than a minute after the start. So nobody walks in fresh behind those who have fought already.
- 2026-12-22: A smaller group may go into a round for bigger ones, at its own risk. Sizes never mix the other way.
- 2026-12-22: Dying, being left inside at the end, or being gone for two minutes costs everything in the bag. Only the pocket comes home, two slots of it.
- 2026-12-22: Key parts don't fit into the pocket, or the most valuable find would carry no risk. Nothing goes in within ten seconds of a hit, so nobody saves the best piece in the middle of a losing fight.
- 2026-12-22: The exits open after three minutes and want ten seconds of standing still. A hit begins that anew. Whoever isn't out when the time is over is lost, also in the ninth second.
- 2026-12-22: Nobody comes into the same round twice, dead or alive, and at most 12 take part in all. Each player has their own trip, so one death costs no friend's bag.
- 2026-12-22: When somebody drops things, what they found goes first. So what they brought stays with their trip, and the ledger is asked less often.
- 2026-12-22: What a dead player leaves can be picked up once the ledger has closed their trip, normally within a moment. Otherwise it could come home twice when the host is lost in that moment.
- 2026-12-22: The world asks the ledger one hand-over at a time, in the order of their numbers. The ledger ignores a number that was overtaken, so two at once could wait for ever. Each player waits for one answer at most, so nobody fills the queue of the others.
- 2026-12-22: The ledger writes down what a request changes, not the request. Later versions with other rules then still read the same past.
- 2026-12-22: The ledger writes one change at a time and waits for both disks. That allows some hundred changes a second, and a raid hour with a thousand players needs a few. Writing several at once is for later, if it is ever needed.
- 2026-12-22: A no to a hand-over is remembered like a yes. The host may hear it late, and must not hear yes after it already acted on no.
- 2026-12-22: A round tells the ledger when it takes nobody any more, and is deleted only when no trip is open to it. The simulation of whole trips showed why: a trip whose opening came late waited for ever for a round that was gone.
- 2026-12-22: The ledger starts only when its two copies prove everything together. Two bad places in different entries mend each other. Two bad ends are refused, because one of them may have been answered already.
- 2026-12-22: The tests of the ledger use the crates of trips and rounds. Only so the real parts are tested together. The programs still know nothing of each other.
- 2026-12-22: First playable expedition as a stand-in in the home world (agreed with the server owner): `Cross` with raid 0 sets out from the own start to a ground away from the homes, `Exit` at the way out brings the bag home, whoever falls or is gone too long leaves the bag lying there for others (`PickUpPart`). No ledger, lobby, crates or pocket yet. Out there teams can hurt each other, and nothing is built or crafted. Save section 13 holds the round.
