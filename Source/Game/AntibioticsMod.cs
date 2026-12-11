using Antibiotics.Core;
using UnityEngine;
using Verse;

namespace Antibiotics.Game
{
    /// <summary>The mod's page in the game's options.</summary>
    /// <remarks>The game names the settings file after this class.</remarks>
    public sealed class AntibioticsMod : Mod
    {
        private const float ScrollBarWidth = 20f;

        private Vector2 scroll;
        private float height = 1000f;

        /// <remarks>The game makes one when it starts, and needs this signature to do it.</remarks>
        public AntibioticsMod(ModContentPack content)
            : base(content)
        {
            Options = GetSettings<SavedOptions>().Options;
            LongEventHandler.ExecuteWhenFinished(() => DefOptions.Apply(Options)); // Once there are defs.
        }

        public static Options Options { get; private set; } = new Options();

        public override string SettingsCategory() => Content.ModMetaData.ShortName;

        public override void WriteSettings()
        {
            base.WriteSettings();
            DefOptions.Apply(Options);
        }

        public override void DoSettingsWindowContents(Rect inRect)
        {
            var view = new Rect(0, 0, inRect.width - ScrollBarWidth, height);
            Widgets.BeginScrollView(inRect, ref scroll, view);
            var page = new Listing_Standard { maxOneColumn = true };
            page.Begin(view);
            DrawPage(page);
            height = page.CurHeight;
            page.End();
            Widgets.EndScrollView();
        }

        private static void DrawPage(Listing_Standard page)
        {
            Title(page, "Antibiotics_Options_Resistance");
            var resistance = Options.Resistance;
            page.CheckboxLabeled("Antibiotics_Option_resistance".Translate(), ref resistance, "Antibiotics_Option_resistance_Tip".Translate().ToString());
            Options.Resistance = resistance;
            if (resistance)
            {
                Sliders(
                    page,
                    Options.DosesBeforeResistance,
                    Options.DosesAtMaxChance,
                    Options.MaxChance,
                    Options.YearsToHalve,
                    Options.NeedlessDoseWeight,
                    Options.PenicillinResistant,
                    Options.TetracyclineResistant);
            }

            page.GapLine();
            Title(page, "Antibiotics_Options_Slowing");
            page.Label("Antibiotics_Options_SlowingNote".Translate().ToString());
            Sliders(
                page,
                Options.Penicillin,
                Options.Tetracycline,
                Options.Luminomycin,
                Options.Quinine,
                Options.Artemisinin,
                Options.TetracyclineMalaria,
                Options.Suramin,
                Options.Oseltamivir);

            page.GapLine();
            Title(page, "Antibiotics_Options_Clearing");
            Sliders(page, Options.GutWorms, Options.MuscleParasites, Options.Mechanites);

            page.GapLine();
            Title(page, "Antibiotics_Options_SnakeOil");
            Sliders(page, Options.SnakeOil);

            page.GapLine();
            Title(page, "Antibiotics_Options_ToxicBuildup");
            Sliders(page, Options.SuccimerPerDay, Options.VitaminCPerDay);

            page.GapLine();
            if (page.ButtonText("Antibiotics_Options_Reset".Translate()))
            {
                Find.WindowStack.Add(Dialog_MessageBox.CreateConfirmation(
                    "Antibiotics_Options_ResetConfirm".Translate(),
                    Options.Reset));
            }
        }

        private static void Title(Listing_Standard page, string key)
        {
            Text.Font = GameFont.Medium;
            page.Label(key.Translate().ToString());
            Text.Font = GameFont.Small;
        }

        private static void Sliders(Listing_Standard page, params Option[] options)
        {
            foreach (var option in options)
            {
                string tip = "Antibiotics_Options_Default".Translate(OptionText.Value(option, option.Default));
                var tipKey = OptionText.LabelKey(option) + "_Tip";
                if (LanguageDatabase.defaultLanguage.HaveTextForKey(tipKey)) // Used if the player's has none.
                {
                    tip = tipKey.Translate() + "\n\n" + tip;
                }

                option.Value = page.SliderLabeled(
                    OptionText.Label(option),
                    (float)option.Value,
                    (float)option.Min,
                    (float)option.Max,
                    tooltip: tip);
            }
        }
    }
}
