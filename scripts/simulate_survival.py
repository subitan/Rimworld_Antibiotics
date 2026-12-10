#!/usr/bin/env python3
"""Print a survival table from docs/BALANCE.md.

    py -3 scripts/simulate_survival.py [infection|plague|malaria|sleeping-sickness|flu]

A simplified model of how RimWorld 1.7 runs a disease: severity and immunity race, and tending
pulls severity down. The disease numbers are the game's own; the drugs' are in
Patches/Diseases.xml. Development only: not shipped with the mod.
"""
import random
import sys

# Per day: severity gain, immunity gain while sick, and severity change at 100% tend quality. Then
# hours between tends, and each drug's slowdown (the factors in Patches/Diseases.xml).
DISEASES = {
    "infection": ((0.84, 0.6441, -0.53), 12,
                  [("No drug", 1.0), ("Penicillin", 0.8), ("Tetracycline", 0.65), ("Luminomycin", 0.45)]),
    "plague": ((0.666, 0.5224, -0.3628), 12,
               [("No drug", 1.0), ("Tetracycline", 0.65), ("Luminomycin", 0.45)]),
    # Malaria hurts blood filtration, which slows immunity by about 5%.
    "malaria": ((0.3702, 0.3145 * 0.95, -0.232), 12,
                [("No drug", 1.0), ("Quinine", 0.85), ("Quinine + tetracycline", 0.85 * 0.95), ("Artemisinin", 0.65)]),
    "sleeping-sickness": ((0.12, 0.10, -0.07), 32, [("No drug", 1.0), ("Suramin", 0.75)]),
    "flu": ((0.2488, 0.2388, -0.0773), 12, [("No drug", 1.0), ("Oseltamivir", 0.9)]),
}

# Immunity gain speed, and average tend quality (None: never tended).
SITUATIONS = [
    ("Decent doctor, in bed", 1.1, 0.48),
    ("Awful doctor, no medicine, up and about", 1.0, 0.12),
    ("No doctor, in bed", 1.1, None),
    ("No doctor, up and about", 1.0, None),
    ("Awful doctor, hungry and worn out", 0.83, 0.12),
    ("No doctor, hungry and worn out", 0.83, None),
    ("No doctor, starving and exhausted", 0.56, None),
]

RUNS = 20000
HOURS = 0.25               # time step
FIRST_TEND = 3             # hours until a doctor gets there
FIRST_DOSE = 4             # hours until the first dose; after that, always dosed
MAX_TEND = 0.7             # without good medicine


def survives(disease, factor, immunity_speed, tend_quality, tend_hours):
    gain, immunity_gain, tend_effect = disease
    immunity_gain *= immunity_speed * random.uniform(0.8, 1.2)     # the game's own luck
    severity, immunity, hour, tended_until, tend = 0.01, 0.0, 0.0, 0.0, 0.0
    while True:
        if tend_quality is not None and hour >= FIRST_TEND and hour >= tended_until:
            tend = min(max(tend_quality + random.uniform(-0.25, 0.25), 0), MAX_TEND)
            tended_until = hour + tend_hours
        rate = gain * (factor if hour >= FIRST_DOSE else 1)
        if hour < tended_until:
            rate += tend_effect * tend
        severity = max(severity + rate * HOURS / 24, 0.001)
        immunity += immunity_gain * HOURS / 24
        hour += HOURS
        if severity >= 1:
            return False
        if immunity >= 1:
            return True


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "infection"
    if name not in DISEASES:
        sys.exit("usage: simulate_survival.py [%s]" % "|".join(DISEASES))
    random.seed(1)
    disease, tend_hours, drugs = DISEASES[name]
    print("| Situation | " + " | ".join(d for d, _ in drugs) + " |")
    print("|---" * (len(drugs) + 1) + "|")
    for label, speed, quality in SITUATIONS:
        odds = [sum(survives(disease, f, speed, quality, tend_hours) for _ in range(RUNS)) / RUNS for _, f in drugs]
        print("| " + label + " | " + " | ".join("%.0f%%" % (100 * o) for o in odds) + " |")


if __name__ == "__main__":
    main()
