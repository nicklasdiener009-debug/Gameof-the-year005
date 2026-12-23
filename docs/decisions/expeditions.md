# Decisions: rounds on an extraction map

All numbers are starting values in `content/source/expeditions.json`. Nobody has played them.

- 2026-12-22: A round lasts 25 minutes, up to 12 players take part, and nobody comes in later than a minute after the start. So nobody walks in fresh behind those who have fought already. Replaced the same day: see the end of this list.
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
- 2026-12-22: Extraction maps are about 2 by 2 km (the person asked for double the size of Tarkov): 24 players and 40 minutes. The numbers are in `content/source/expeditions.json`; the map size is nowhere in the rules.
- 2026-12-23: A guard stands at every guard spot and fights like a player with a sword, so strikes, guards and wounds are the same against it. It draws on whoever comes within 14 m and is seen, follows up to 40 m from its spot, strikes every two and a half seconds and walks back when they are gone. It holds its sword against a strike in four of ten moments, so a feint or a second try gets through. Struck down, it stays down for the round. What a fallen player leaves can be picked up as soon as the ledger has closed their trip.
- 2026-12-23: Players are told of guards like of other bodies (numbers from 2^31 on), also while they only stand, within the sight they have of other teams. No new message. The stand-ins show them in brass.

2026-12-23. What the fallen left shows to players like a parcel: all that lies at one spot is one heap, once the ledger
has closed their trip. Anybody who finds it takes from it, whole or in part; it uses the parcel messages, no new ones.

- 2026-12-23: A player sets off at the Expedition Gate. The whole bag is the kit: choosing it is choosing what to carry. In a round the use key takes from the chest within reach and leaves at a way out, and no chest screen exists. The map of the expeditions is made when the game is built (`unreal/make.py`, needs numpy and scipy).

- 2026-12-23: Ready names a pack by hash. Changing destination withdraws readiness. Welcome names the actual pack even after a restart. New rounds store its 16-byte hash in section 31. Earlier rounds retain their original sections and use Sunken Abbey when several packs are installed, or the sole configured pack as before. Keep the packs of running rounds available until everybody comes home.

The game build places Sunken Abbey in `Data/Made/abbey.ffmap`. Abbey Valley, King's Road and Salt Mine are in `Data/Made/expeditions/` as `abbey.ffmap`, `kings_road.ffmap` and `salt_mine.ffmap`. Pass each file separately with `--round-map` to a standalone server. The game host loads them automatically. Both builds need numpy, scipy and Pillow to make the large maps.

To play the three large packs through the server in a test, run from the repository root:

```sh
python3 world/build_extraction.py target/expeditions --packs-only
FF_DESTINATIONS="$PWD/target/expeditions" cargo test -p ff-server --test destinations -- --ignored
```
