# Changelog

What changed for players, newest first. `release.py upload` posts a version's list as its
Steam Workshop change note, so keep entries short and leave out development-only changes.

## 0.4.0

- New name: Antibiotics is now What Doesn't Kill You: Antibiotics & Other Medicines, with a new cover image. It's the same mod, so your subscription and saves carry over.
- Options: in the game's mod options, change how much each drug helps and how resistance works, or turn resistance off.
- Antibiotic resistance: the more penicillin and tetracycline your colony uses, the likelier a new bacterial disease is a resistant strain, up to 15%. Against one, penicillin does nothing and tetracycline only slows it by 20%. Luminomycin always works. A dose given to someone it can't help counts as three. The effect of past doses halves every year.
- Snake oil: a pricey tonic that does next to nothing. Make it from beer and chemfuel, and sell it to someone else. In existing saves, allow it in your stockpiles, or it won't be stored.
- Succimer: a new drug that clears toxic buildup three times as fast as the body alone, and still helps while a colonist is exposed. Research it in the Antibiotics tab, after medicine production. In existing saves, allow it in your stockpiles, or it won't be stored.
- Vitamin C: a cheap tablet pressed from berries at a crafting spot or drug lab, with its own early research. It clears a little toxic buildup each day, even while exposed. In existing saves, allow it in your stockpiles, or it won't be stored.
- Going back to 0.3? Back up your save first. The first time you load it in 0.3, you may see red errors, and your snake oil, succimer, vitamin C and resistance will be gone. Save and load again, and the errors should stop.
- Only tested on RimWorld 1.7. It should work on 1.4 to 1.6 too; if something doesn't, please report it.

## 0.3.0

- Antibiotics now slow the disease instead of boosting immunity. Penicillin treats infected wounds and lung rot (20% slower). Tetracycline (35%) and luminomycin (55%) treat every bacterial disease.
- Six new drugs, each with its own research: quinine and artemisinin for malaria, suramin for sleeping sickness, oseltamivir for flu, albendazole for gut worms and muscle parasites, and decoherin for mechanites.
- Luminomycin also usually clears out parasites.
- Drugs for the same disease don't stack, except tetracycline with the malaria drugs. A drug also slows recovery, so stop dosing a colonist once they're immune.
- Antibiotics you already have are now "(Legacy)" versions that work as before. They can't be made or bought any more. Existing bills at workbenches make the new ones.
- In existing saves, allow all nine new drugs in your stockpiles and shelves, or they won't be stored. If a drug policy schedules an old antibiotic, it will use the Legacy one until you change it.
- Tribal traders no longer sell antibiotics.
- Only tested on RimWorld 1.7. On 1.4, which we have no way to test, penicillin also stacks with luminomycin. If something doesn't work on an older version, please report it.

## 0.2.0

- Rewrote the drug descriptions to say what they do: speed up immunity gain, not slow the disease.
- The drugs' info cards now link to their effects.
- Penicillin is stronger (+15% immunity gain speed, was +5%), cheaper to make (1 beer, was 2) and worth 15 silver (was 10).
- Luminomycin is worth 120 silver (was 50), so it's no longer worth less than its ingredients.
- The antibiotics are now next to penoxycyline in drug policies.
- New colors so you can tell the drugs apart: pink penicillin, orange tetracycline, teal luminomycin.

## 0.1.2

- Added support for RimWorld 1.6 and 1.7.
- Fixed Luminomycin using Tetracycline's art.
- Added placeholder art for single Penicillin items.
- No gameplay changes: the three drugs work as before.
