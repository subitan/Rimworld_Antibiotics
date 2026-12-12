using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Xml.Linq;
using Antibiotics.Core;
using Antibiotics.Game;
using RimWorld;
using Verse;

namespace Antibiotics.PlayTests
{
    internal static class OptionsTests
    {
        private static Options Options => AntibioticsMod.Options;

        private static AntibioticsMod Mod => LoadedModManager.GetMod<AntibioticsMod>();

        [PlayTest]
        private static void Slowing_can_be_changed()
        {
            CheckSlowing(Options.Penicillin, "Penicillin", "WoundInfection", "ScariaInfection", "LungRot");
            CheckSlowing(Options.Tetracycline, "Tetracycline", "WoundInfection", "ScariaInfection", "Plague", "Animal_Plague", "LungRot", "BloodRot");
            CheckSlowing(Options.Luminomycin, "Luminomycin", "WoundInfection", "ScariaInfection", "Plague", "Animal_Plague", "LungRot", "BloodRot");
            CheckSlowing(Options.Quinine, "Quinine", "Malaria");
            CheckSlowing(Options.Artemisinin, "Artemisinin", "Malaria");
            CheckSlowing(Options.TetracyclineMalaria, "Tetracycline", "Malaria");
            CheckSlowing(Options.Suramin, "Suramin", "SleepingSickness");
            CheckSlowing(Options.Oseltamivir, "Oseltamivir", "Flu", "Animal_Flu");
        }

        [PlayTest]
        private static void Slowing_of_resistant_strains_can_be_changed() => WithDefaultsAfter(() =>
        {
            Options.PenicillinResistant.Value = 7;
            Options.TetracyclineResistant.Value = 12;
            Mod.WriteSettings();
            var strain = ResistantInfection();

            var slowing = Slowing(strain.Pawn, strain, "Antibiotics_PenicillinEffect");
            Check.Equal(0.07, slowing, 1e-5, "penicillin");
            Check.True(strain.CompTipStringExtra!.ToLower().Contains("penicillin 7%, tetracycline 12%"), strain.CompTipStringExtra);

            Options.Penicillin.Value = 3;
            Mod.WriteSettings();
            Check.Equal(0.03, Slowing(strain.Pawn, strain, "Antibiotics_PenicillinEffect"), 1e-5, "no better than on a normal strain");
            Check.True(strain.CompTipStringExtra!.ToLower().Contains("penicillin 3%"), strain.CompTipStringExtra);
            var description = HediffDef.Named("Antibiotics_PenicillinEffect").Description;
            Check.True(description.Contains("3% more slowly (a resistant strain, 3%)"), description);
        });

        [PlayTest]
        private static void Clearing_can_be_changed() => WithDefaultsAfter(() =>
        {
            CheckClearing(Options.GutWorms, 48, "GutWorms");
            CheckClearing(Options.MuscleParasites, 96, "MuscleParasites");
            CheckClearing(Options.Mechanites, 84, "FibrousMechanites", "SensoryMechanites");
        });

        [PlayTest]
        private static void Snake_oil_can_be_changed() => WithDefaultsAfter(() =>
        {
            var effect = HediffDef.Named("Antibiotics_SnakeOilEffect").stages[0];
            Check.Equal(0.02, effect.statOffsets.GetStatOffsetFromList(StatDefOf.ImmunityGainSpeed), 1e-6);
            Options.SnakeOil.Value = 30;
            Mod.WriteSettings();
            Check.Equal(0.3, effect.statOffsets.GetStatOffsetFromList(StatDefOf.ImmunityGainSpeed), 1e-6);
        });

        [PlayTest]
        private static void Succimer_can_be_changed() => WithDefaultsAfter(() =>
        {
            var succimer = HediffDef.Named("Antibiotics_SuccimerEffect").CompProps<HediffCompProperties_ClearsToxicBuildup>();
            var vitaminC = HediffDef.Named("Antibiotics_VitaminCEffect").CompProps<HediffCompProperties_ClearsToxicBuildup>();
            Check.Equal(0.16, succimer.severityPerDay, 1e-6);
            Check.Equal(0.04, vitaminC.severityPerDay, 1e-6);
            Options.SuccimerPerDay.Value = 55;
            Options.VitaminCPerDay.Value = 9;
            Mod.WriteSettings();
            Check.Equal(0.55, succimer.severityPerDay, 1e-6);
            Check.Equal(0.09, vitaminC.severityPerDay, 1e-6);
        });

        [PlayTest]
        private static void Without_resistance_a_resistant_strain_acts_normal() => WithDefaultsAfter(() =>
        {
            var strain = ResistantInfection();
            Options.Resistance = false;
            Check.True(!strain.Resistant, "not resistant");
            Check.True(!strain.parent.Label.Contains("resistant"), strain.parent.Label);
            Check.Equal(0.2, Slowing(strain.Pawn, strain, "Antibiotics_PenicillinEffect"), 1e-5);
            Options.Resistance = true;
            Check.True(strain.Resistant, "resistant again");
        });

        [PlayTest]
        private static void Descriptions_show_the_options() => WithDefaultsAfter(() =>
        {
            CheckText("Tetracycline", "35% more slowly (a resistant strain, 20%), and malaria 5%");
            CheckText("Luminomycin", "Gut worms take about 2 days on average, and muscle parasites about 4 days");
            CheckText("Decoherin", "about 3.5 days");
            CheckText("Succimer", "clears 16% of toxic buildup a day");
            CheckText("VitaminC", "clears 4% of toxic buildup a day");

            Options.Tetracycline.Value = 41;
            Options.GutWorms.Value = 1;
            Mod.WriteSettings();
            CheckText("Tetracycline", "41% more slowly (a resistant strain, 20%), and malaria 5%");
            CheckText("Albendazole", "about 1 day to");

            foreach (var def in DefDatabase<HediffDef>.AllDefs.Where(def => def.defName.StartsWith("Antibiotics_")))
            {
                Check.True(!def.Description.Contains("{"), def.defName);
            }

            void CheckText(string drug, string expected)
            {
                var def = HediffDef.Named($"Antibiotics_{drug}Effect");
                Check.True(def.description.Contains(expected), def.description);
                Check.True(def.Description.Contains(expected), def.Description);
            }
        });

        [PlayTest]
        private static void Options_survive_closing_the_game() => WithDefaultsAfter(() =>
        {
            Options.Resistance = false;
            Options.Mechanites.Value = 7.5;
            Mod.WriteSettings();
            var loaded = Saved();
            Check.True(!loaded.Resistance, "resistance off");
            Check.Equal(7.5, loaded.Mechanites.Value);
            Check.Equal(20, loaded.Penicillin.Value);

            Options.Reset();
            Mod.WriteSettings();
            loaded = Saved();
            Check.True(loaded.Resistance, "resistance on");
            Check.Equal(3.5, loaded.Mechanites.Value);
        });

        [PlayTest]
        private static void Options_apply_again_when_a_game_starts() => WithDefaultsAfter(() =>
        {
            var comp = HediffDef.Named("GutWorms").comps.OfType<HediffCompProperties_Clearable>().Single();
            comp.mtbHours = 1;
            Current.Game.GetComponent<ResistanceTracker>().FinalizeInit();
            Check.Equal(48, comp.mtbHours);
        });

        [PlayTest]
        private static void Every_option_has_a_name()
        {
            Check.True(Mod.SettingsCategory() == "What Doesn't Kill You: Antibiotics", Mod.SettingsCategory());
            foreach (var option in Options.All)
            {
                Check.True(("Antibiotics_Option_" + option.Name).CanTranslate(), option.Name);
            }
        }

        // The options replace numbers in Patches/, 1.4/Patches/ and Defs/, which would otherwise be misleading.
        [PlayTest]
        private static void Defaults_match_the_patches()
        {
            var folder = Path.Combine(Mod.Content.RootDir, "Patches");
            var patches = new[] { "Diseases.xml", "Removals.xml" }.Select(file => XDocument.Load(Path.Combine(folder, file))).ToList();
            var removals14 = XDocument.Load(Path.Combine(Mod.Content.RootDir, "1.4", "Patches", "Removals.xml"));
            var slowing = new Dictionary<string, Option>
            {
                ["Antibiotics_PenicillinEffect"] = Options.Penicillin,
                ["Antibiotics_TetracyclineEffect"] = Options.Tetracycline,
                ["Antibiotics_LuminomycinEffect"] = Options.Luminomycin,
                ["Antibiotics_QuinineEffect"] = Options.Quinine,
                ["Antibiotics_ArtemisininEffect"] = Options.Artemisinin,
                ["Antibiotics_SuraminEffect"] = Options.Suramin,
                ["Antibiotics_OseltamivirEffect"] = Options.Oseltamivir,
            };

            var factors = patches.SelectMany(patch => patch.Descendants("factor")).ToList();
            Check.True(factors.Count > 20, "found the factors");
            foreach (var factor in factors)
            {
                var drug = factor.Parent!.Element("hediffDef")!.Value;
                var malaria = factor.Ancestors("Operation").Single().Element("xpath")!.Value.Contains("Malaria");
                var option = malaria && drug == "Antibiotics_TetracyclineEffect" ? Options.TetracyclineMalaria : slowing[drug];
                Check.Equal(1 - (option.Default / 100), (double)factor, 1e-9, drug);
            }

            CheckToxinClearing("Succimer.xml", Options.SuccimerPerDay);
            CheckToxinClearing("VitaminC.xml", Options.VitaminCPerDay);
            CheckDefNumber("Penicillin.xml", "resistantFactor", 1 - (Options.PenicillinResistant.Default / 100));
            CheckDefNumber("Tetracycline.xml", "resistantFactor", 1 - (Options.TetracyclineResistant.Default / 100));
            CheckDefNumber("SnakeOil.xml", "ImmunityGainSpeed", Options.SnakeOil.Default / 100);

            var days = new[] { Options.GutWorms, Options.MuscleParasites, Options.Mechanites, Options.Mechanites, Options.Mechanites };
            foreach (var (name, removals) in new[] { ("Patches/Removals.xml", patches[1]), ("1.4/Patches/Removals.xml", removals14) })
            {
                var hours = removals.Descendants("mtbHours").Select(element => (double)element / 24).ToList();
                Check.True(hours.SequenceEqual(days.Select(option => option.Default)), $"{name}: " + string.Join(", ", hours));
            }
        }

        private static void CheckSlowing(Option option, string drug, params string[] diseases) => WithDefaultsAfter(() =>
        {
            option.Value = 33;
            Mod.WriteSettings();
            foreach (var disease in Diseases.Installed(diseases))
            {
                var pawn = NewColonist();
                var comp = pawn.health.AddHediff(HediffDef.Named(disease)).TryGetComp<HediffComp_Immunizable>();
                Check.Equal(0.33, Slowing(pawn, comp, $"Antibiotics_{drug}Effect"), 1e-5, $"{drug} on {disease}");
            }

            var comps = DefDatabase<HediffDef>.AllDefs
                .Where(def => def.comps != null)
                .SelectMany(def => def.comps.OfType<HediffCompProperties_Immunizable>(), (def, comp) => (def, comp));
            foreach (var (def, comp) in comps.Where(pair => pair.comp.severityFactorsFromHediffs != null))
            {
                foreach (var factor in comp.severityFactorsFromHediffs)
                {
                    var changed = diseases.Contains(def.defName) && factor.HediffDef.defName == $"Antibiotics_{drug}Effect";
                    Check.True((Math.Abs(factor.Factor - 0.67) < 1e-5) == changed, $"{factor.HediffDef} on {def} when changing {option.Name}");
                }
            }
        });

        private static void CheckDefNumber(string file, string element, double expected)
        {
            var found = XDocument.Load(Path.Combine(Mod.Content.RootDir, "Defs", file)).Descendants(element).ToList();
            Check.Equal(1, found.Count, 0, $"{element} in {file}");
            Check.Equal(expected, (double)found[0], 1e-9, $"{element} in {file}");
        }

        private static void CheckToxinClearing(string file, Option option)
        {
            var comp = XDocument.Load(Path.Combine(Mod.Content.RootDir, "Defs", file))
                .Descendants("li").Single(li => (string?)li.Attribute("Class") == "Antibiotics.Game.HediffCompProperties_ClearsToxicBuildup");
            Check.Equal(option.Default / 100, (double)comp.Element("severityPerDay")!, 1e-9, file);
        }

        private static void CheckClearing(Option option, int normalHours, params string[] diseases)
        {
            foreach (var disease in diseases)
            {
                var comp = HediffDef.Named(disease).comps.OfType<HediffCompProperties_Clearable>().Single();
                Check.Equal(normalHours, comp.mtbHours, 0, disease);
                option.Value = 6.5;
                Mod.WriteSettings();
                Check.Equal(156, comp.mtbHours, 0, disease);
                option.Reset();
                Mod.WriteSettings();
            }
        }

        /// <summary>How much a drug slows a disease, from 0 to 1.</summary>
        private static double Slowing(Pawn pawn, HediffComp_Immunizable disease, string drug)
        {
            var before = disease.SeverityChangePerDay();
            var effect = pawn.health.AddHediff(HediffDef.Named(drug));
            var after = disease.SeverityChangePerDay();
            pawn.health.RemoveHediff(effect);
            return 1 - (after / before);
        }

        private static HediffComp_BacterialStrain ResistantInfection()
        {
            var strain = NewColonist().health.AddHediff(HediffDef.Named("WoundInfection")).TryGetComp<HediffComp_BacterialStrain>();
            strain.Resistant = true;
            return strain;
        }

        private static Options Saved() =>
            LoadedModManager.ReadModSettings<SavedOptions>(Mod.Content.FolderName, nameof(AntibioticsMod)).Options;

        private static void WithDefaultsAfter(Action test)
        {
            try
            {
                test();
            }
            finally
            {
                Options.Reset();
                Mod.WriteSettings();
            }
        }

        private static Pawn NewColonist()
        {
            var pawn = PawnGenerator.GeneratePawn(PawnKindDefOf.Colonist, Faction.OfPlayer);
            pawn.health.RemoveAllHediffs();
            GenSpawn.Spawn(pawn, CellFinder.RandomClosewalkCellNear(Find.CurrentMap.Center, Find.CurrentMap, 20), Find.CurrentMap);
            return pawn;
        }
    }
}
