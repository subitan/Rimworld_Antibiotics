using System.Collections.Generic;
using System.Linq;
using Verse;

namespace Antibiotics.Game
{
    /// <summary>
    /// For the effect of a drug that bacteria can become resistant to: each dose counts toward
    /// resistance, and a resistant strain shrugs some of it off.
    /// </summary>
    public sealed class HediffCompProperties_Resistible : HediffCompProperties
    {
        /// <summary>What the drug multiplies a resistant strain's progress by. 1 is no effect.</summary>
        public float resistantFactor = 1f;

        public HediffCompProperties_Resistible()
        {
            compClass = typeof(HediffComp_Resistible);
        }

        public override IEnumerable<string> ConfigErrors(HediffDef parentDef)
        {
            foreach (var error in base.ConfigErrors(parentDef))
            {
                yield return error;
            }

            if (!(resistantFactor >= 0))
            {
                yield return "resistantFactor can't be negative";
            }
        }
    }

    /// <inheritdoc cref="HediffCompProperties_Resistible"/>
    public sealed class HediffComp_Resistible : HediffComp
    {
        public override void CompPostPostAdd(DamageInfo? dinfo) => CountDose();

        // A dose taken while an earlier one still works.
        public override void CompPostMerged(Hediff other) => CountDose();

        private void CountDose()
        {
            if (Colony.Includes(Pawn))
            {
                ResistanceTracker.Current?.Pressure.AddDose(needed: Pawn.health.hediffSet.hediffs.Any(IsTreated));
            }
        }

        private bool IsTreated(Hediff disease) =>
            disease.TryGetComp<HediffComp_Immunizable>()?.Props.severityFactorsFromHediffs
                ?.Any(drug => drug.HediffDef == Def) == true;
    }
}
