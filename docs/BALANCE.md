# How much the drugs help

Antibiotics slow a bacterial disease down, so that the colonist's immunity can win the race. The
pace we're aiming for:

- **Penicillin** (slows disease by 20%) takes away certain death. It's touch and go, but they have
  a shot, with or without a doctor.
- **Tetracycline** (35%) makes up for some missing care. A terrible doctor and a colonist in bad
  shape can still lose.
- **Luminomycin** (55%) is a glitterworld miracle drug. It takes a lot going wrong at once to die:
  they'll make it, they just might be down a bit while they get there.

## Chance of surviving a wound infection

| Situation | No drug | Penicillin | Tetracycline | Luminomycin |
|---|---|---|---|---|
| Decent doctor, in bed | 82% | 100% | 100% | 100% |
| Awful doctor, no medicine, up and about | 4% | 54% | 96% | 100% |
| No doctor, in bed | 0% | 52% | 94% | 100% |
| No doctor, up and about | 0% | 28% | 74% | 100% |
| Awful doctor, hungry and worn out | 0% | 9% | 60% | 100% |
| No doctor, hungry and worn out | 0% | 0% | 28% | 100% |
| No doctor, starving and exhausted | 0% | 0% | 0% | 12% |

Plague odds are similar or a little better. A drug also slows recovery while it lasts, so a
colonist on luminomycin takes longer to get back on their feet after becoming immune (see below).

In the game, a dirty room makes catching an infection more likely, but doesn't make one a colonist
already has any worse. In the table, poor care, hunger and exhaustion are what sink people.

## Why recovery is slower

The game applies a drug's slowdown to the whole disease, so it slows recovery as well as decline.
That has a reason in the world, too:

- **Penicillin and tetracycline:** the bacteria that survive the drug do it by going dormant.
  Dormant bacteria barely spread, but the immune system also has a harder time finding them. Real
  bacteria do this, sometimes hiding inside immune cells. They're called
  [persisters](https://pmc.ncbi.nlm.nih.gov/articles/PMC11252167/).
- **Luminomycin:** its nanorobots wall the bacteria up in tiny capsules. That stops them spreading,
  but it also shields them from the immune system until the nanorobots shut down.

So once a colonist is immune, they recover faster if you stop dosing them.

## Where the numbers come from

`scripts/simulate_survival.py` prints this table (`simulate_survival.py plague` for plague). It's a
simplified model built on RimWorld 1.7's own numbers, not results from play. It assumes an
otherwise healthy adult whose first dose is four hours in and who never misses one after that:

| In the table | Means |
|---|---|
| Decent doctor | 48% average tend quality, every 12 hours |
| Awful doctor | 12% average tend quality, every 12 hours |
| In bed | Immunity builds 10% faster |
| Hungry and worn out | Immunity builds 17% slower (urgently hungry and very tired) |
| Starving and exhausted | Immunity builds 44% slower |
