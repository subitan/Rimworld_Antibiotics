using System;
using System.Linq;
using Antibiotics.Core;
using Antibiotics.Game;
using RimWorld;
using Verse;

namespace Antibiotics.PlayTests
{
    internal static class ResistanceTests
    {
        private const string Penicillin = "Antibiotics_Penicillin";
        private const string Tetracycline = "Antibiotics_Tetracycline";
        private const string Luminomycin = "Antibiotics_Luminomycin";
        private const string SnakeOil = "Antibiotics_SnakeOil";
        private const string Succimer = "Antibiotics_Succimer";

        private static ResistanceTracker Tracker => Current.Game.GetComponent<ResistanceTracker>();

        private static ResistancePressure Pressure => Tracker.Pressure;

        [PlayTest]
        private static void Only_bacterial_diseases_have_strains()
        {
            foreach (var disease in Diseases.Installed("WoundInfection", "ScariaInfection", "Plague", "Animal_Plague", "LungRot", "BloodRot"))
            {
                Check.True(Catch(NewColonist(), disease) is HediffComp_BacterialStrain, disease);
            }

            foreach (var disease in new[] { "Flu", "Animal_Flu", "Malaria", "SleepingSickness" })
            {
                Check.True(!(Catch(NewColonist(), disease) is HediffComp_BacterialStrain), disease);
            }
        }

        [PlayTest]
        private static void Drugs_work_normally_on_a_normal_strain()
        {
            foreach (var disease in new[] { "WoundInfection", "LungRot" })
            {
                CheckSlowing(disease, Penicillin, resistant: false, 0.8);
                CheckSlowing(disease, Tetracycline, resistant: false, 0.65);
                CheckSlowing(disease, Luminomycin, resistant: false, 0.45);
            }

            foreach (var disease in Diseases.Installed("Plague", "BloodRot"))
            {
                CheckSlowing(disease, Penicillin, resistant: false, 1);
                CheckSlowing(disease, Tetracycline, resistant: false, 0.65);
                CheckSlowing(disease, Luminomycin, resistant: false, 0.45);
            }
        }

        [PlayTest]
        private static void Cheap_drugs_are_weaker_on_a_resistant_strain()
        {
            foreach (var disease in Diseases.Installed("WoundInfection", "LungRot", "Plague", "BloodRot"))
            {
                CheckSlowing(disease, Penicillin, resistant: true, 1);
                CheckSlowing(disease, Tetracycline, resistant: true, 0.8);
                CheckSlowing(disease, Luminomycin, resistant: true, 0.45);
            }
        }

        [PlayTest]
        private static void A_dose_that_is_needed_counts_once()
        {
            foreach (var drug in new[] { Penicillin, Tetracycline })
            {
                var colonist = NewColonist();
                Catch(colonist, "WoundInfection");
                Check.Equal(1, DosesCounted(colonist, drug), 1e-9);
                Check.Equal(1, DosesCounted(colonist, drug), 1e-9); // While the first still works.
            }
        }

        [PlayTest]
        private static void A_dose_that_is_not_needed_counts_three_times()
        {
            Check.Equal(3, DosesCounted(NewColonist(), Penicillin), 1e-9);
            Check.Equal(3, DosesCounted(NewColonist(), Tetracycline), 1e-9);

            var colonist = NewColonist();
            Catch(colonist, "Malaria"); // Tetracycline treats it, but penicillin doesn't.
            Check.Equal(3, DosesCounted(colonist, Penicillin), 1e-9);
            Check.Equal(1, DosesCounted(colonist, Tetracycline), 1e-9);
        }

        [PlayTest]
        private static void Other_drugs_and_other_people_do_not_count()
        {
            Check.Equal(0, DosesCounted(NewColonist(), Luminomycin));
            Check.Equal(0, DosesCounted(NewColonist(), SnakeOil));
            Check.Equal(0, DosesCounted(NewColonist(), Succimer));
            Check.Equal(0, DosesCounted(NewOutsider(), Penicillin));
        }

        [PlayTest]
        private static void A_prisoner_counts()
        {
            var prisoner = NewOutsider();
            prisoner.guest.SetGuestStatus(Faction.OfPlayer, GuestStatus.Prisoner);
            Check.Equal(3, DosesCounted(prisoner, Penicillin), 1e-9);
        }

        [PlayTest]
        private static void Overuse_breeds_resistant_strains()
        {
            ForgetDoses();
            Check.Equal(0, ResistantOutOf(200, NewColonist()));
            Check.Equal(0, LettersSent());

            Overuse();
            Check.Equal(0, ResistantOutOf(200, NewOutsider()));
            Check.Equal(0, LettersSent());

            Check.Equal(30, ResistantOutOf(200, NewColonist()), 20); // 15%, give or take a lot of luck.
            Check.Equal(1, LettersSent());
            ForgetDoses();
        }

        [PlayTest]
        private static void Both_lungs_rot_from_the_same_strain()
        {
            ForgetDoses();
            var colonist = NewColonist();
            CatchInLung(colonist, 0).Resistant = true;
            Check.True(CatchInLung(colonist, 1).Resistant, "resistant in both");

            colonist = NewColonist();
            CatchInLung(colonist, 0);
            Overuse();
            for (var i = 0; i < 100; i++)
            {
                var second = CatchInLung(colonist, 1);
                Check.True(!second.Resistant, "normal in both");
                colonist.health.RemoveHediff(second.parent);
            }

            ForgetDoses();
        }

        [PlayTest]
        private static void A_resistant_strain_is_labeled()
        {
            var strain = (HediffComp_BacterialStrain)Catch(NewColonist(), "WoundInfection");
            Check.True(!strain.parent.Label.Contains("resistant"), strain.parent.Label);
            strain.Resistant = true;
            Check.True(strain.parent.Label.Contains("resistant"), strain.parent.Label);
            Check.True(strain.CompTipStringExtra!.Contains("tetracycline 20%"), strain.CompTipStringExtra);
        }

        [PlayTest]
        private static Action A_strain_survives_saving_and_loading()
        {
            var resistant = NewColonist();
            ((HediffComp_BacterialStrain)Catch(resistant, "Plague")).Resistant = true;
            var normal = NewColonist();
            Catch(normal, "Plague");
            return () =>
            {
                Check.True(StrainAfterLoading(resistant).Resistant, "the resistant one");
                Check.True(!StrainAfterLoading(normal).Resistant, "the normal one");
            };
        }

        [PlayTest]
        private static Action Only_the_first_resistant_strain_sends_a_letter()
        {
            Announce();
            Check.Equal(1, LettersSent());
            return () =>
            {
                Announce();
                Check.Equal(1, LettersSent());
            };

            void Announce() =>
                Tracker.AnnounceResistance(PawnsFinder.AllMaps_FreeColonists.First(), HediffDef.Named("Plague"));
        }

        private static HediffComp_BacterialStrain StrainAfterLoading(Pawn before) =>
            PawnsFinder.AllMaps_FreeColonists.Single(pawn => pawn.thingIDNumber == before.thingIDNumber)
                .health.hediffSet.hediffs.Single(hediff => hediff.def.defName == "Plague")
                .TryGetComp<HediffComp_BacterialStrain>();

        private static void CheckSlowing(string disease, string drug, bool resistant, double expected)
        {
            var colonist = NewColonist();
            var comp = Catch(colonist, disease);
            ((HediffComp_BacterialStrain)comp).Resistant = resistant;
            var before = comp.SeverityChangePerDay();
            Take(colonist, drug);
            Check.Equal(expected, comp.SeverityChangePerDay() / before, 1e-5, $"{drug} on {disease}");
        }

        private static double DosesCounted(Pawn pawn, string drug)
        {
            ForgetDoses();
            Take(pawn, drug);
            return Pressure.Doses;
        }

        private static int ResistantOutOf(int count, Pawn pawn)
        {
            var resistant = 0;
            for (var i = 0; i < count; i++)
            {
                var strain = (HediffComp_BacterialStrain)Catch(pawn, "WoundInfection");
                resistant += strain.Resistant ? 1 : 0;
                pawn.health.RemoveHediff(strain.parent);
            }

            return resistant;
        }

        private static int LettersSent() =>
            Find.LetterStack.LettersListForReading.Count(letter => letter.Label.ToString().Contains("Resistant"));

        /// <summary>Makes resistance as likely as it gets.</summary>
        private static void Overuse()
        {
            for (var i = 0; i < 50; i++)
            {
                Pressure.AddDose(needed: false);
            }
        }

        private static void ForgetDoses() => Pressure.Fade(10000);

        private static void Take(Pawn pawn, string drug) =>
            ThingMaker.MakeThing(ThingDef.Named(drug)).Ingested(pawn, 0);

        private static HediffComp_Immunizable Catch(Pawn pawn, string disease) =>
            pawn.health.AddHediff(HediffDef.Named(disease)).TryGetComp<HediffComp_Immunizable>();

        private static HediffComp_BacterialStrain CatchInLung(Pawn pawn, int lung) =>
            pawn.health.AddHediff(
                HediffDef.Named("LungRot"),
                pawn.RaceProps.body.GetPartsWithDef(BodyPartDefOf.Lung)[lung]).TryGetComp<HediffComp_BacterialStrain>();

        private static Pawn NewColonist() => NewPawn(Faction.OfPlayer);

        private static Pawn NewOutsider() => NewPawn(Faction.OfAncients);

        private static Pawn NewPawn(Faction faction)
        {
            var pawn = PawnGenerator.GeneratePawn(PawnKindDefOf.Colonist, faction);
            pawn.health.RemoveAllHediffs();
            var map = Find.CurrentMap;
            GenSpawn.Spawn(pawn, CellFinder.RandomClosewalkCellNear(map.Center, map, 20), map);
            return pawn;
        }
    }
}
