# How the mod works

Each drug treats what it would in real life, or close to it, by slowing a disease or clearing it.
(The exceptions are snake oil, which treats nothing, and the [Legacy drugs](#legacy-drugs).) The drugs
are XML. [Antibiotic resistance](#resistance), [the options](#options), and succimer's and vitamin C's
clearing of toxic buildup are [code](#code), as are the comp classes that the XML names. The mod
doesn't use Harmony.
[BALANCE.md](BALANCE.md) lists what each drug does, and how strong it's meant to feel.
[MEDICINE.md](MEDICINE.md) has the real medicine behind them.

Rules that every change keeps to:

- Saves from earlier versions keep loading.
- DLC and other mods' content is optional.

## Drugs and diseases

| Disease | How the game runs it | What a drug does | How |
| --- | --- | --- | --- |
| Wound infection, scaria infection, plague, malaria, sleeping sickness, flu | Races against immunity | Slows it | The game's `severityFactorsFromHediffs`, in `Patches/` |
| Lung rot, blood rot | Steady worsening, then goes away | Slows it | Same; its `SeverityPerDay` comp is swapped for an `Immunizable` one with the same rate and no immunity |
| Gut worms, muscle parasites | Go away after enough tending | Clears them sooner | `HediffCompProperties_Clearable`, the mod's own subclass of the game's `RemoveIfOtherHediff`, in `Patches/`: clears after a random time |
| Fibrous and sensory mechanites | Go away after 15-30 days | Clears them sooner | Same |
| Toxic buildup | Clears slowly, unless still exposed | Clears more of it, even while exposed | `HediffCompProperties_ClearsToxicBuildup` on the drug's effect, in `Defs/`: takes away a set amount a day |

Side effects:

- The game applies the same factor to recovery. While a dose lasts, a colonist who is already immune
  also gets better more slowly (tending is not affected). The in-game reason is in
  [BALANCE.md](BALANCE.md): what survives the drug is hidden from the immune
  system. Undoing it would take code.
- Drugs for the same disease don't stack (the stronger one replaces the weaker), except
  tetracycline with the malaria drugs. On 1.4, penicillin and luminomycin do. Legacy drugs stack with
  the new ones.
- Resurrecting a colonist, and the game's other cures that look for diseases with immunity, treat
  lung rot and blood rot as one.

## Resistance

[BALANCE.md](BALANCE.md#resistance) has the rules and numbers. How it works:

- **Counting doses:** penicillin's and tetracycline's effects have a comp, `HediffComp_Resistible`,
  that counts each dose given to someone in the colony: members, animals, prisoners and guests. A
  dose is needed if they have any disease that it slows, resistant or not.
- **The count:** `ResistanceTracker` saves it with the game, and fades it daily.
- **Strains:** a patch makes each bacterial disease use `HediffComp_BacterialStrain` in place of the
  game's immunity comp, which it builds on. When someone in the colony falls ill, it decides whether
  the strain is resistant. If so, it labels the disease, and swaps the drugs' normal effect for the
  one set on their `HediffComp_Resistible`. If another mod has replaced the comp already, that
  disease never becomes resistant.

## Options

The player can change most of the mod's numbers on its page in the game's mod options. They apply to
every save.

- **The list:** `Options` in `Source/Core` has each one's default and range. The settings file keeps
  only those that differ from the default, by name, so renaming one loses what players set.
- **Taking effect:** the code that runs resistance reads the options directly. `DefOptions` puts the
  rest into the game's data at startup, when a colony starts or loads, and when the page is closed.
  They replace the numbers in `Patches/` and `Defs/`.
- **Descriptions:** where a drug effect's description has an option's name in braces, such as
  `{penicillin}`, `DefOptions` fills in its value.

## Code

| Folder | Holds | Built for |
| --- | --- | --- |
| `Source/Core` | The rules. Knows nothing about the game. | .NET Framework 4.7.2 and .NET 10 |
| `Source/Core.Tests` | The rules' tests, which run without the game | .NET 10 |
| `Source/Game` | What connects the rules to the game | Each RimWorld version |
| `Source/PlayTests` | Tests of `Source/Game`, which run inside the game | RimWorld 1.7 |

The DLLs aren't in git. `release.py build` has Bazel make them, and puts each RimWorld version's in
its own folder, such as `1.7/Assemblies`. 1.4-1.6 run on .NET Framework 4.7.2, and 1.7 on .NET 10.
They can't share a build, because a method in the game can differ between versions even where the
code that calls it doesn't.

## RimWorld versions

The mod supports 1.4-1.7. `LoadFolders.xml` says which folders each one loads. They share everything
but the DLLs, except that 1.4 spells one setting differently, so it has its own
`1.4/Patches/Removals.xml`.

Only 1.7 is tested in the game. 1.4-1.6 are supported on a best-effort basis: the C# is
compiled against each of them on every pull request, and bugs reported on them are tested there.

## Saves

A save from 0.3 loads without errors. One from 0.4 also loads in 0.3 or without the mod: the game logs
an error for each thing it no longer knows, such as a drug, a recipe or the resistance data, and drops
it. Once the game is saved again, those errors are gone.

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
