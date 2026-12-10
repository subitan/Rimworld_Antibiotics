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

        public bool Resistant
        {
            get => resistant;
            set => resistant = value;
        }

        public override string? CompLabelInBracketsExtra =>
            Join(", ", base.CompLabelInBracketsExtra, "Antibiotics_Resistant");

        public override string? CompTipStringExtra =>
            Join("\n", base.CompTipStringExtra, "Antibiotics_ResistantTip");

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
                resistant = earlier.Resistant;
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
            if (!resistant || Props.severityFactorsFromHediffs == null)
            {
                return change;
            }

            // The game has applied each drug's normal factor, so replace it with the resistant one.
            foreach (var drug in Props.severityFactorsFromHediffs)
            {
                var resistible = drug.HediffDef?.CompProps<HediffCompProperties_Resistible>();
                if (resistible != null && drug.Factor > 0 && Pawn.health.hediffSet.HasHediff(drug.HediffDef))
                {
                    change *= resistible.resistantFactor / drug.Factor;
                }
            }

            return change;
        }

        private string? Join(string separator, string? text, string key)
        {
            if (!resistant)
            {
                return text;
            }

            string extra = key.Translate();
            return text.NullOrEmpty() ? extra : text + separator + extra;
        }
    }
}
