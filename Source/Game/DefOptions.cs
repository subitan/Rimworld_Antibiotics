using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using Antibiotics.Core;
using RimWorld;
using Verse;

namespace Antibiotics.Game
{
    /// <summary>Puts the player's options into the game's data, where most of them take effect.</summary>
    internal static class DefOptions
    {
        private static readonly string[] Bacterial =
            { "WoundInfection", "ScariaInfection", "Plague", "Animal_Plague", "LungRot", "BloodRot" };

        // The descriptions as they were loaded, with options' names in braces.
        private static readonly ConditionalWeakTable<HediffDef, string> Descriptions =
            new ConditionalWeakTable<HediffDef, string>();

        public static void Apply(Options options)
        {
            SetSlowing(options.Penicillin, "Antibiotics_PenicillinEffect", Bacterial);
            SetSlowing(options.Tetracycline, "Antibiotics_TetracyclineEffect", Bacterial);
            SetSlowing(options.Luminomycin, "Antibiotics_LuminomycinEffect", Bacterial);
            SetSlowing(options.Quinine, "Antibiotics_QuinineEffect", "Malaria");
            SetSlowing(options.Artemisinin, "Antibiotics_ArtemisininEffect", "Malaria");
            SetSlowing(options.TetracyclineMalaria, "Antibiotics_TetracyclineEffect", "Malaria");
            SetSlowing(options.Suramin, "Antibiotics_SuraminEffect", "SleepingSickness");
            SetSlowing(options.Oseltamivir, "Antibiotics_OseltamivirEffect", "Flu", "Animal_Flu");

            SetResistantSlowing(options.PenicillinResistant, "Antibiotics_PenicillinEffect");
            SetResistantSlowing(options.TetracyclineResistant, "Antibiotics_TetracyclineEffect");

            SetClearing(options.GutWorms, "GutWorms");
            SetClearing(options.MuscleParasites, "MuscleParasites");
            SetClearing(options.Mechanites, "FibrousMechanites", "SensoryMechanites");

            SetImmunityGain(options.SnakeOil, "Antibiotics_SnakeOilEffect");

            SetToxinClearing(options.SuccimerPerDay, "Antibiotics_SuccimerEffect");
            SetToxinClearing(options.VitaminCPerDay, "Antibiotics_VitaminCEffect");

            Describe(options);
        }

        private static void SetSlowing(Option option, string drug, params string[] diseases)
        {
            foreach (var factor in CompsOf<HediffCompProperties_Immunizable>(diseases)
                .Where(comp => comp.severityFactorsFromHediffs != null)
                .SelectMany(comp => comp.severityFactorsFromHediffs)
                .Where(factor => factor.HediffDef?.defName == drug))
            {
                SetPrivate(factor, "factor", Factor(option));
            }
        }

        private static void SetResistantSlowing(Option option, string drug)
        {
            foreach (var comp in CompsOf<HediffCompProperties_Resistible>(drug))
            {
                comp.resistantFactor = Factor(option);
            }
        }

        private static void SetClearing(Option option, params string[] diseases)
        {
            foreach (var comp in CompsOf<HediffCompProperties_Clearable>(diseases))
            {
                comp.mtbHours = (int)Math.Round(option.Value * GenDate.HoursPerDay);
            }
        }

        private static void SetToxinClearing(Option option, string effect)
        {
            foreach (var comp in CompsOf<HediffCompProperties_ClearsToxicBuildup>(effect))
            {
                comp.severityPerDay = (float)(option.EffectiveValue / 100);
            }
        }

        private static void SetImmunityGain(Option option, string effect)
        {
            foreach (var modifier in HediffDef.Named(effect).stages
                .SelectMany(stage => stage.statOffsets)
                .Where(modifier => modifier.stat == StatDefOf.ImmunityGainSpeed))
            {
                modifier.value = (float)(option.Value / 100);
            }
        }

        private static void Describe(Options options)
        {
            foreach (var def in DefDatabase<HediffDef>.AllDefs.Where(def => def.defName.StartsWith("Antibiotics_")))
            {
                var template = Descriptions.GetValue(def, key => key.description);
                def.description = options.All.Aggregate(
                    template,
                    (text, option) => text.Replace("{" + option.Name + "}", OptionText.Value(option, option.EffectiveValue)));
                SetPrivate(def, "descriptionCached", null);
            }
        }

        // Some diseases need DLC.
        private static IEnumerable<T> CompsOf<T>(params string[] defNames) =>
            defNames
                .Select(name => DefDatabase<HediffDef>.GetNamedSilentFail(name))
                .Where(def => def?.comps != null)
                .SelectMany(def => def.comps)
                .OfType<T>();

        private static float Factor(Option slowing) => (float)(1 - (slowing.EffectiveValue / 100));

        private static void SetPrivate<T>(T owner, string name, object? value)
        {
            var field = typeof(T).GetField(name, BindingFlags.Instance | BindingFlags.NonPublic)
                ?? throw new MissingFieldException(typeof(T).FullName, name);
            field.SetValue(owner, value);
        }
    }
}
