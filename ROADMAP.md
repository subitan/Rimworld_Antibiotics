# Roadmap

Where this mod is headed, and why. Items move between milestones as plans change; anything
under "Ideas" is a candidate, not a commitment. [docs/DESIGN.md](docs/DESIGN.md) describes how the
mod works today.

## Released

- **0.1.2:** support for RimWorld 1.6 and 1.7.
- **0.2:** descriptions that match what the drugs do, art for each drug, and a balance pass.
- **0.3:** drugs that treat particular diseases instead of boosting immunity, and six new drugs.

## 0.4: What Doesn't Kill You

A new name, antibiotic resistance, options, snake oil, succimer and vitamin C. The resistance numbers are starting guesses.

### The new name (done)

**What Doesn't Kill You: Antibiotics & Other Medicines**, with the tagline *"Take two and call me in the
mourning."* It has two meanings: the drugs keep colonists alive long enough to get stronger, and
resistance does the same for the bacteria.

The `packageId` stays `subitan.antibiotics`, so subscriptions, other mods' load-order rules and saves
keep working. The research tab and the drugs keep their names.

### Antibiotic resistance (done)

Using a lot of penicillin and tetracycline makes some new bacterial diseases resistant to them.
[docs/BALANCE.md](docs/BALANCE.md#resistance) has the numbers. Drug-resistant malaria is real, but
left out to keep this simple.

### Options (done)

A page in the game's mod options to change how strong the drugs are and how resistance works.
[docs/DESIGN.md](docs/DESIGN.md#options) says how it works.

### Snake oil (done)

An expensive cure-all that does next to nothing. It doesn't count toward resistance.

### Succimer (done)

A chelator for toxic buildup: it clears some every day, on top of the body's own clearing, and keeps
working while the colonist is still exposed.

### Vitamin C (done)

A weak chelator that tribes can make from berries.

## Later

- Remove the Legacy drugs, a few releases after 0.3 (see [docs/DESIGN.md](docs/DESIGN.md)).
- Optional support for diseases added by popular mods. First survey which common mods add
  diseases and how they progress; then cover them with patches that apply only when that mod is
  loaded (`MayRequire` / `PatchOperationFindMod`). Not planned in detail yet.

## Ideas

- Traders: confirm in game which traders already sell antibiotics through the `Drugs` category,
  and whether tech levels limit it; tune with `tradeTags` or `TraderKindDef` patches if needed.
- Work with drug policies, so sick colonists are dosed automatically.
- Translations (move player-facing strings into `Languages/`).
- Recovery: drugs slow recovery too, by design (see [docs/BALANCE.md](docs/BALANCE.md)), so players
  have to stop dosing once a colonist is immune. Code could make that automatic; if so, update
  BALANCE.md, DESIGN.md and the descriptions to match.
- Scurvy: a new disease from a diet without fruit or vegetables, which vitamin C and berries
  prevent and cure.
