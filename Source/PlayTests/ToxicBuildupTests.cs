using System.Linq;
using Antibiotics.Game;
using RimWorld;
using Verse;

namespace Antibiotics.PlayTests
{
    internal static class ToxicBuildupTests
    {
        [PlayTest]
        private static void Succimer_clears_toxic_buildup_on_top_of_the_body()
        {
            var pawn = NewColonist();
            var toxins = AddToxins(pawn, 0.5f);
            var body = toxins.TryGetComp<HediffComp_Immunizable>().SeverityChangePerDay();
            Check.True(body < 0, "the body clears it alone");

            ThingMaker.MakeThing(ThingDef.Named("Antibiotics_Succimer")).Ingested(pawn, 0);
            Check.Equal(body, toxins.TryGetComp<HediffComp_Immunizable>().SeverityChangePerDay(), 1e-6, "the body's own pace");

            Succimer(pawn).Clear(GenDate.TicksPerDay);
            Check.Equal(0.34, toxins.Severity, 1e-4, "a day of succimer");
        }

        [PlayTest]
        private static void Succimer_works_on_polluted_ground()
        {
            if (!ModsConfig.BiotechActive)
            {
                return; // Pollution comes from Biotech.
            }

            var map = Find.CurrentMap;
            var cell = CellFinder.RandomClosewalkCellNear(map.Center, map, 20);
            var wasPolluted = cell.IsPolluted(map);
            var pawn = NewColonist();
            for (var i = 0; i < 20 && pawn.GetStatValue(StatDefOf.ToxicEnvironmentResistance) >= 1; i++)
            {
                pawn = NewColonist();
            }

            try
            {
                map.pollutionGrid.SetPolluted(cell, true);
                GenSpawn.Spawn(pawn, cell, map);
                var toxins = AddToxins(pawn, 0.5f);
                Check.Equal(0, toxins.TryGetComp<HediffComp_Immunizable>().SeverityChangePerDay(), 0, "the body stops clearing");

                ThingMaker.MakeThing(ThingDef.Named("Antibiotics_Succimer")).Ingested(pawn, 0);
                Succimer(pawn).Clear(GenDate.TicksPerDay / 2);
                Check.Equal(0.42, toxins.Severity, 1e-4, "half a day of succimer");
            }
            finally
            {
                pawn.Destroy();
                map.pollutionGrid.SetPolluted(cell, wasPolluted);
            }
        }

        [PlayTest]
        private static void Succimer_works_as_the_game_ticks()
        {
            var pawn = NewColonist();
            var toxins = AddToxins(pawn, 0.5f);
            ThingMaker.MakeThing(ThingDef.Named("Antibiotics_Succimer")).Ingested(pawn, 0);
            var effect = pawn.health.hediffSet.hediffs.Single(hediff => hediff.def.defName == "Antibiotics_SuccimerEffect");

            var now = Find.TickManager.TicksGame;
            try
            {
                for (var tick = now + 1; tick <= now + (GenDate.TicksPerDay / 2); tick++)
                {
                    Find.TickManager.DebugSetTicksGame(tick);
                    effect.PostTick();
                }
            }
            finally
            {
                Find.TickManager.DebugSetTicksGame(now);
            }

            Check.Equal(0.42, toxins.Severity, 1e-3, "half a day of succimer");
        }

        [PlayTest]
        private static void Succimer_ends_toxic_buildup()
        {
            var pawn = NewColonist();
            var toxins = AddToxins(pawn, 0.05f);
            ThingMaker.MakeThing(ThingDef.Named("Antibiotics_Succimer")).Ingested(pawn, 0);
            Succimer(pawn).Clear(GenDate.TicksPerDay);
            Check.Equal(0, toxins.Severity, 0, "severity");
            Check.True(toxins.ShouldRemove, "the game removes it on its next health tick");
        }

        [PlayTest]
        private static void Vitamin_c_clears_a_little()
        {
            var pawn = NewColonist();
            var toxins = AddToxins(pawn, 0.5f);
            ThingMaker.MakeThing(ThingDef.Named("Antibiotics_VitaminC")).Ingested(pawn, 0);
            Clearing(pawn, "Antibiotics_VitaminCEffect").Clear(GenDate.TicksPerDay);
            Check.Equal(0.46, toxins.Severity, 1e-4, "a day of vitamin C");
        }

        [PlayTest]
        private static void Vitamin_c_adds_to_succimer()
        {
            var pawn = NewColonist();
            var toxins = AddToxins(pawn, 0.5f);
            ThingMaker.MakeThing(ThingDef.Named("Antibiotics_Succimer")).Ingested(pawn, 0);
            ThingMaker.MakeThing(ThingDef.Named("Antibiotics_VitaminC")).Ingested(pawn, 0);
            Succimer(pawn).Clear(GenDate.TicksPerDay);
            Clearing(pawn, "Antibiotics_VitaminCEffect").Clear(GenDate.TicksPerDay);
            Check.Equal(0.30, toxins.Severity, 1e-4, "a day of both");
        }

        [PlayTest]
        private static void Succimer_does_nothing_without_toxic_buildup()
        {
            var pawn = NewColonist();
            ThingMaker.MakeThing(ThingDef.Named("Antibiotics_Succimer")).Ingested(pawn, 0);
            Succimer(pawn).Clear(GenDate.TicksPerDay);
            Check.True(!pawn.health.hediffSet.HasHediff(HediffDefOf.ToxicBuildup), "no toxic buildup");
        }

        private static Hediff AddToxins(Pawn pawn, float severity)
        {
            var toxins = HediffMaker.MakeHediff(HediffDefOf.ToxicBuildup, pawn);
            toxins.Severity = severity;
            pawn.health.AddHediff(toxins);
            return toxins;
        }

        private static HediffComp_ClearsToxicBuildup Succimer(Pawn pawn) => Clearing(pawn, "Antibiotics_SuccimerEffect");

        private static HediffComp_ClearsToxicBuildup Clearing(Pawn pawn, string effect) =>
            pawn.health.hediffSet.hediffs.Single(hediff => hediff.def.defName == effect)
                .TryGetComp<HediffComp_ClearsToxicBuildup>();

        // Not on the map, where the ground might be polluted and stop the body clearing toxins.
        private static Pawn NewColonist()
        {
            var pawn = PawnGenerator.GeneratePawn(PawnKindDefOf.Colonist, Faction.OfPlayer);
            pawn.health.RemoveAllHediffs();
            return pawn;
        }
    }
}
