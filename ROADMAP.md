# Roadmap

Where this mod is headed, and why. Items move between milestones as plans change; anything
under "Ideas" is a candidate, not a commitment. [docs/DESIGN.md](docs/DESIGN.md) describes how the
mod works today.

## Released

- **0.1.2:** support for RimWorld 1.6 and 1.7.
- **0.2:** descriptions that match what the drugs do, art for each drug, and a balance pass.
- **0.3:** drugs that treat particular diseases instead of boosting immunity, and six new drugs.
- **0.4:** a new name (What Doesn't Kill You), antibiotic resistance, an options page, snake oil, and
  succimer and vitamin C for toxic buildup.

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
