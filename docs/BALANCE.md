# How much the drugs help

These are the defaults. Players can change most of the numbers in the mod's options.

Most of these drugs slow a disease down, so that the colonist's immunity can win the race. The pace
we're aiming for, taking bacterial diseases as the model:

- **Penicillin** (slows disease by 20%) takes away certain death. It's touch and go, but they have
  a shot, with or without a doctor.
- **Tetracycline** (35%) makes up for some missing care. A terrible doctor and a colonist in bad
  shape can still lose.
- **Luminomycin** (55%) is a glitterworld miracle drug. It takes a lot going wrong at once to die:
  they'll make it, they just might be down a bit while they get there.

Where that pace would make a disease too easy, the drug is weaker. [MEDICINE.md](MEDICINE.md) has
the real medicine behind each one.

## Every drug

| Drug | Treats | Effect | A dose lasts |
|---|---|---|---|
| Penicillin | Wound infection, scaria infection, lung rot | Slows 20% | 1 day |
| Tetracycline | All bacterial diseases | Slows 35% | 1 day |
| | Malaria | Slows 5% | |
| Luminomycin | All bacterial diseases | Slows 55% | 4 days |
| | Parasites | Usually clears them | |
| Quinine | Malaria | Slows 15% | 1 day |
| Artemisinin | Malaria | Slows 35% | 1 day |
| Suramin | Sleeping sickness | Slows 25% | 1 day |
| Oseltamivir | Flu | Slows 10%, can cause vomiting | 1 day |
| Albendazole | Gut worms | Clears them in 2 days on average | 1 day |
| | Muscle parasites | Clears them in 4 days on average | |
| Decoherin | Fibrous and sensory mechanites | Clears them in 3.5 days on average | 1 day |
| Succimer | Toxic buildup | Clears 16% a day, on top of the body's 8% | 1 day |
| Vitamin C | Toxic buildup | Clears 4% a day, on top of the body's 8% | 1 day |
| Snake oil | Nothing | Immunity builds 2% faster | 1 day |

The bacterial diseases are wound infection, scaria infection, plague, lung rot and (with Royalty)
blood rot. Flu and plague include the animal kinds.

Limits that keep the game from getting too easy:

- Drugs for the same disease don't stack: a stronger one replaces a weaker one. The
  exception is tetracycline with the malaria drugs; in real life it's paired with quinine. On RimWorld
  1.4, penicillin and luminomycin stack too.
- Taking several doses at once doesn't make them work any better or faster.
- Curing mechanites also ends the benefits they bring, and decoherin is expensive.
- Succimer and vitamin C add up, but they can't outpace fresh toxins. Toxic fallout, or polluted
  ground with Biotech, adds about 40% a day, and with Biotech it also stops the body's own clearing.
  So there they only slow the buildup, unless the colonist also resists toxins.
- Snake oil sells for a lot, but it's slow to make. Flake is still the better earner, per hour of
  drug lab work.

## Resistance

The colony's use of penicillin and tetracycline makes bacteria resistant to them. These numbers are
starting guesses.

| | Normal strain | Resistant strain |
|---|---|---|
| Penicillin | Slows 20% | No effect |
| Tetracycline | Slows 35% | Slows 20% |
| Luminomycin | Slows 55% | Slows 55% |

- The colony keeps one count of doses. A dose counts as three if the person has nothing it treats.
- A new bacterial disease has no chance of being resistant until the count reaches 30. The chance then
  rises steadily to 15% at 130, where the count stops.
- The count halves each year, whether or not more doses are taken. So even a careless colony can
  recover in about two years.
- The strain is decided when someone in the colony falls ill, and stays the same until they recover. If
  they get the same disease somewhere else meanwhile, such as a second infected wound, it's the same
  strain.

## Chance of surviving

Wound infection (plague odds are similar or a little better, but penicillin doesn't treat it):

| Situation | No drug | Penicillin | Tetracycline | Luminomycin |
|---|---|---|---|---|
| Decent doctor, in bed | 82% | 100% | 100% | 100% |
| Awful doctor, no medicine, up and about | 4% | 54% | 96% | 100% |
| No doctor, in bed | 0% | 52% | 94% | 100% |
| No doctor, up and about | 0% | 28% | 74% | 100% |
| Awful doctor, hungry and worn out | 0% | 9% | 60% | 100% |
| No doctor, hungry and worn out | 0% | 0% | 28% | 100% |
| No doctor, starving and exhausted | 0% | 0% | 0% | 12% |

Malaria:

| Situation | No drug | Quinine | Quinine + tetracycline | Artemisinin |
|---|---|---|---|---|
| Decent doctor, in bed | 95% | 100% | 100% | 100% |
| Awful doctor, no medicine, up and about | 13% | 58% | 69% | 100% |
| No doctor, in bed | 14% | 57% | 67% | 100% |
| No doctor, up and about | 0% | 32% | 44% | 92% |
| Awful doctor, hungry and worn out | 0% | 9% | 23% | 82% |
| No doctor, hungry and worn out | 0% | 0% | 0% | 49% |
| No doctor, starving and exhausted | 0% | 0% | 0% | 0% |

Sleeping sickness:

| Situation | No drug | Suramin |
|---|---|---|
| Decent doctor, in bed | 97% | 100% |
| Awful doctor, no medicine, up and about | 21% | 94% |
| No doctor, in bed | 25% | 92% |
| No doctor, up and about | 0% | 72% |
| Awful doctor, hungry and worn out | 0% | 53% |
| No doctor, hungry and worn out | 0% | 25% |
| No doctor, starving and exhausted | 0% | 0% |

Flu:

| Situation | No drug | Oseltamivir |
|---|---|---|
| Decent doctor, in bed | 95% | 100% |
| Awful doctor, no medicine, up and about | 48% | 73% |
| No doctor, in bed | 61% | 83% |
| No doctor, up and about | 36% | 62% |
| Awful doctor, hungry and worn out | 0% | 26% |
| No doctor, hungry and worn out | 0% | 13% |
| No doctor, starving and exhausted | 0% | 0% |

In the game, a dirty room makes catching an infection more likely, but doesn't make one a colonist
already has any worse. In these tables, poor care, hunger and exhaustion are what sink people.

## Why recovery is slower

The game applies a drug's slowdown to the whole disease, so it slows recovery as well as decline.
That has a reason in the world, too: what survives the drug is hidden from the immune system.

- **Penicillin, tetracycline, quinine and artemisinin:** the survivors go dormant. They barely
  spread, but the immune system also has a harder time finding them. Real bacteria do this,
  sometimes hiding inside immune cells. They're called
  [persisters](https://pmc.ncbi.nlm.nih.gov/articles/PMC11252167/).
- **Luminomycin:** its nanorobots wall the bacteria up in tiny capsules. That stops them spreading,
  but it also shields them from the immune system until the nanorobots shut down.
- **Suramin:** the surviving parasites hide deep in the skin and fat.
- **Oseltamivir:** it traps new viruses inside the cells that made them.

So once a colonist is immune, they recover faster if you stop dosing them. Lung rot and blood rot
are different: they run a fixed course, so the drug only buys time.

## Where the numbers come from

`scripts/simulate_survival.py` prints these tables. It's a simplified model built on RimWorld 1.7's
own numbers, not results from play. It assumes an otherwise healthy adult whose first dose is four
hours in and who never misses one after that:

| In the tables | Means |
|---|---|
| Decent doctor | 48% average tend quality, as often as the disease can be tended |
| Awful doctor | 12% average tend quality, as often as the disease can be tended |
| In bed | Immunity builds 10% faster |
| Hungry and worn out | Immunity builds 17% slower (urgently hungry and very tired) |
| Starving and exhausted | Immunity builds 44% slower |
