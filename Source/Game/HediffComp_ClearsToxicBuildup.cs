using System.Collections.Generic;
using RimWorld;
using Verse;

namespace Antibiotics.Game
{
    /// <summary>
    /// For the effect of a chelating drug: while it lasts, it takes toxic buildup away at a steady
    /// rate, on top of the body's own clearing and even while the body is still exposed to toxins.
    /// </summary>
    public sealed class HediffCompProperties_ClearsToxicBuildup : HediffCompProperties
    {
        /// <summary>How much toxic buildup it takes away in a day, from 0 to 1.</summary>
        public float severityPerDay;

        public HediffCompProperties_ClearsToxicBuildup()
        {
            compClass = typeof(HediffComp_ClearsToxicBuildup);
        }

        public override IEnumerable<string> ConfigErrors(HediffDef parentDef)
        {
            foreach (var error in base.ConfigErrors(parentDef))
            {
                yield return error;
            }

            if (!(severityPerDay >= 0))
            {
                yield return "severityPerDay can't be negative";
            }
        }
    }

    /// <inheritdoc cref="HediffCompProperties_ClearsToxicBuildup"/>
    public sealed class HediffComp_ClearsToxicBuildup : HediffComp
    {
        private const int Interval = 200;

        private HediffCompProperties_ClearsToxicBuildup Props => (HediffCompProperties_ClearsToxicBuildup)props;

        // Every version from 1.4 on calls this each tick that the hediff ticks.
        public override void CompPostTick(ref float severityAdjustment)
        {
            if (Pawn.IsHashIntervalTick(Interval))
            {
                Clear(Interval);
            }
        }

        /// <summary>Takes away as much toxic buildup as this many ticks' worth.</summary>
        public void Clear(int ticks)
        {
            var toxins = Pawn.health.hediffSet.GetFirstHediffOfDef(HediffDefOf.ToxicBuildup);
            if (toxins != null)
            {
                toxins.Severity -= Props.severityPerDay * ticks / GenDate.TicksPerDay;
            }
        }
    }
}
