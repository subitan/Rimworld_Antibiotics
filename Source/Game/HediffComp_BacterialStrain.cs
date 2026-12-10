using System;
using System.Collections.Generic;
using System.Linq;
using Verse;

namespace Antibiotics.Game
{
    /// <summary>
    /// The game's immunity comp, for a bacterial disease: each case may be of a strain that resists
    /// some drugs (see <see cref="HediffCompProperties_Resistible"/>).
    /// </summary>
    public class HediffComp_BacterialStrain : HediffComp_Immunizable
    {
        private bool resistant;

        /// <summary>Always false while the player has resistance turned off.</summary>
        public bool Resistant
        {
            get => resistant && AntibioticsMod.Options.Resistance;
            set => resistant = value;
        }

        public override string? CompLabelInBracketsExtra =>
            Join(", ", base.CompLabelInBracketsExtra, () => "Antibiotics_Resistant".Translate());

        public override string? CompTipStringExtra =>
            Join("\n", base.CompTipStringExtra, () => "Antibiotics_ResistantTip".Translate(ResistedDrugs()));

        public override void CompPostPostAdd(DamageInfo? dinfo)
        {
            base.CompPostPostAdd(dinfo);
            var tracker = ResistanceTracker.Current;
            if (tracker == null || !Colony.Includes(Pawn))
            {
                return;
            }

            // Someone's cases of a disease are all the same strain. The game gives lung rot to each
            // lung separately.
            var earlier = Pawn.health.hediffSet.hediffs
                .Where(hediff => hediff != parent && hediff.def == Def)
                .Select(hediff => hediff.TryGetComp<HediffComp_BacterialStrain>())
                .FirstOrDefault();
            if (earlier != null)
            {
                resistant = earlier.resistant;
                return;
            }

            resistant = tracker.Pressure.StartsResistant(Rand.Value);
            if (resistant)
            {
                tracker.AnnounceResistance(Pawn, Def);
            }
        }

        public override void CompExposeData()
        {
            base.CompExposeData();
            Scribe_Values.Look(ref resistant, "antibioticsResistant");
        }

        public override float SeverityChangePerDay()
        {
            var change = base.SeverityChangePerDay();
            if (!Resistant)
            {
                return change;
            }

            // The game has applied each drug's normal factor, so replace it with the resistant one.
            foreach (var (drug, normal, resisted) in DrugFactors())
            {
                if (normal > 0 && Pawn.health.hediffSet.HasHediff(drug))
                {
                    change *= resisted / normal;
                }
            }

            return change;
        }

        /// <summary>
        /// Each drug that a resistant strain resists, with what it multiplies the progress of a normal
        /// strain and a resistant one by.
        /// </summary>
        private IEnumerable<(HediffDef Drug, float Normal, float Resisted)> DrugFactors()
        {
            foreach (var drug in Props.severityFactorsFromHediffs ?? new List<HediffDefFactor>())
            {
                var resistible = drug.HediffDef?.CompProps<HediffCompProperties_Resistible>();
                if (resistible != null)
                {
                    // A drug never works better on a resistant strain.
                    yield return (drug.HediffDef!, drug.Factor, Math.Max(resistible.resistantFactor, drug.Factor));
                }
            }
        }

        private string ResistedDrugs() =>
            string.Join(", ", DrugFactors().Select(drug => $"{drug.Drug.label} {Math.Round((1 - drug.Resisted) * 100)}%"));

        private string? Join(string separator, string? text, Func<string> getExtra)
        {
            if (!Resistant)
            {
                return text;
            }

            var extra = getExtra();
            return text.NullOrEmpty() ? extra : text + separator + extra;
        }
    }
}
