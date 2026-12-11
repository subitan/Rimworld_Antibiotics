using RimWorld;
using Verse;

namespace Antibiotics.PlayTests
{
    internal static class ToxicBuildupTests
    {
        [PlayTest]
        private static void Succimer_makes_toxic_buildup_clear_three_times_as_fast()
        {
            var pawn = NewColonist();
            var toxins = HediffMaker.MakeHediff(HediffDefOf.ToxicBuildup, pawn);
            toxins.Severity = 0.5f;
            pawn.health.AddHediff(toxins);
            var comp = toxins.TryGetComp<HediffComp_Immunizable>();
            var before = comp.SeverityChangePerDay();
            Check.True(before < 0, "the body clears it alone");

            ThingMaker.MakeThing(ThingDef.Named("Antibiotics_Succimer")).Ingested(pawn, 0);

            Check.True(pawn.health.hediffSet.HasHediff(HediffDef.Named("Antibiotics_SuccimerEffect")), "succimer taken");
            Check.Equal(3, comp.SeverityChangePerDay() / before, 1e-5);
        }

        [PlayTest]
        private static void Succimer_does_not_make_toxic_buildup()
        {
            var pawn = NewColonist();
            ThingMaker.MakeThing(ThingDef.Named("Antibiotics_Succimer")).Ingested(pawn, 0);
            Check.True(!pawn.health.hediffSet.HasHediff(HediffDefOf.ToxicBuildup), "no toxic buildup");
        }

        // Not on the map, where the ground might be polluted and stop the body clearing toxins.
        private static Pawn NewColonist()
        {
            var pawn = PawnGenerator.GeneratePawn(PawnKindDefOf.Colonist, Faction.OfPlayer);
            pawn.health.RemoveAllHediffs();
            return pawn;
        }
    }
}
