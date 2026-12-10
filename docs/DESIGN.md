# How the mod works

Each drug treats what it would in real life, or close to it, by slowing a disease or clearing it.
(The exceptions are snake oil, which treats nothing, and the [Legacy drugs](#legacy-drugs).) The mod
is all XML, with no code and no Harmony.
[BALANCE.md](BALANCE.md) lists what each drug does, and how strong it's meant to feel.
[MEDICINE.md](MEDICINE.md) has the real medicine behind them.

Rules that every change keeps to:

- Saves from earlier versions keep loading.
- DLC and other mods' content is optional.

## Drugs and diseases

| Disease | How the game runs it | What a drug does | How (in `Patches/`) |
| --- | --- | --- | --- |
| Wound infection, scaria infection, plague, malaria, sleeping sickness, flu | Races against immunity | Slows it | The game's `severityFactorsFromHediffs` |
| Lung rot, blood rot | Steady worsening, then goes away | Slows it | Same; its `SeverityPerDay` comp is swapped for an `Immunizable` one with the same rate and no immunity |
| Gut worms, muscle parasites | Go away after enough tending | Clears them sooner | `RemoveIfOtherHediff`, after a random time |
| Fibrous and sensory mechanites | Go away after 15-30 days | Clears them sooner | Same |

Side effects:

- The game applies the same factor to recovery. While a dose lasts, a colonist who is already immune
  also gets better more slowly (tending is not affected). The in-game reason is in
  [BALANCE.md](BALANCE.md): what survives the drug is hidden from the immune
  system. Undoing it would need C#.
- Drugs for the same disease don't stack (the stronger one replaces the weaker), except
  tetracycline with the malaria drugs. On 1.4, penicillin and luminomycin do. Legacy drugs stack with
  the new ones.
- Resurrecting a colonist, and the game's other cures that look for diseases with immunity, treat
  lung rot and blood rot as one.

## RimWorld versions

The mod supports 1.4-1.7. All of them load the same files, except that 1.4 spells one setting
differently, so it has its own `1.4/Patches/Removals.xml` (see `LoadFolders.xml`).

Only 1.7 is tested in the game. 1.4-1.6 are supported on a best-effort basis: the C# is
compiled against each of them on every pull request, and bugs reported on them are tested there.

## Legacy drugs

The original three drugs stay as "(Legacy)" items in `Defs/Legacy/`: same defNames, same effects (as
of 0.2), so saves load with no conversion and stock can be used up. Nothing new supplies them:

- No recipes: they inherit from `DrugPillBase`, not `MakeableDrugPillBase`.
- `tradeability` is `Sellable`: colonists can sell them, traders never stock them.
- `techLevel` is `Archotech`: the game's random loot picks drugs up to a tech level.

Saved bills: the recipes for penicillin, tetracycline and luminomycin use the names the game generated
for the old ones (`Make_Penicillin`, `Make_PenicillinBulk` and so on), so old bills make the new drug. Research
projects keep their defNames.

Nothing outside `Defs/Legacy/` refers to these, so deleting that folder removes them. Leftover items
in saves then disappear with a load error, unless a back-compatibility converter (which is C#) turns
them into the new drugs.
