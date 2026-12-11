using System.Collections.Generic;

namespace Antibiotics.Core
{
    /// <summary>Everything the player can change about the mod.</summary>
    public sealed class Options
    {
        private readonly List<Option> all = new List<Option>();

        public Options()
        {
            DosesBeforeResistance = Add("dosesBeforeResistance", OptionUnit.Number, 30, 0, 300, 5);
            DosesAtMaxChance = Add("dosesAtMaxChance", OptionUnit.Number, 130, 5, 500, 5);
            MaxChance = Add("maxChance", OptionUnit.Percent, 15, 0, 100, 1);
            YearsToHalve = Add("yearsToHalve", OptionUnit.Years, 1, 0.25, 10, 0.25);
            NeedlessDoseWeight = Add("needlessDoseWeight", OptionUnit.Number, 3, 1, 10, 0.5);

            Penicillin = AddSlowing("penicillin", 20);
            Tetracycline = AddSlowing("tetracycline", 35);
            Luminomycin = AddSlowing("luminomycin", 55);
            Quinine = AddSlowing("quinine", 15);
            Artemisinin = AddSlowing("artemisinin", 35);
            TetracyclineMalaria = AddSlowing("tetracyclineMalaria", 5);
            Suramin = AddSlowing("suramin", 25);
            Oseltamivir = AddSlowing("oseltamivir", 10);

            PenicillinResistant = AddSlowing("penicillinResistant", 0, limit: Penicillin);
            TetracyclineResistant = AddSlowing("tetracyclineResistant", 20, limit: Tetracycline);

            GutWorms = AddDays("gutWorms", 2);
            MuscleParasites = AddDays("muscleParasites", 4);
            Mechanites = AddDays("mechanites", 3.5);

            SnakeOil = Add("snakeOil", OptionUnit.Percent, 2, 0, 50, 1);

            SuccimerPerDay = Add("succimerPerDay", OptionUnit.Percent, 16, 0, 100, 1);
            VitaminCPerDay = Add("vitaminCPerDay", OptionUnit.Percent, 4, 0, 100, 1);
        }

        /// <summary>Whether bacteria can be resistant at all.</summary>
        public bool Resistance { get; set; } = true;

        /// <summary>How many doses it takes before a new disease can be resistant.</summary>
        public Option DosesBeforeResistance { get; }

        /// <summary>How many doses it takes to reach <see cref="MaxChance"/>.</summary>
        public Option DosesAtMaxChance { get; }

        /// <summary>The greatest chance that a new disease is resistant.</summary>
        public Option MaxChance { get; }

        /// <summary>How long it takes to forget half of the doses.</summary>
        public Option YearsToHalve { get; }

        /// <summary>How many doses it counts as when the patient has nothing that the drug treats.</summary>
        public Option NeedlessDoseWeight { get; }

        /// <summary>How much penicillin slows a resistant strain. Never more than a normal one.</summary>
        public Option PenicillinResistant { get; }

        /// <summary>How much tetracycline slows a resistant strain. Never more than a normal one.</summary>
        public Option TetracyclineResistant { get; }

        // How much each drug slows the diseases it treats.
        public Option Penicillin { get; }

        public Option Tetracycline { get; }

        public Option TetracyclineMalaria { get; }

        public Option Luminomycin { get; }

        public Option Quinine { get; }

        public Option Artemisinin { get; }

        public Option Suramin { get; }

        public Option Oseltamivir { get; }

        // How long a drug takes to clear each disease, on average.
        public Option GutWorms { get; }

        public Option MuscleParasites { get; }

        public Option Mechanites { get; }

        /// <summary>How much faster snake oil makes immunity build.</summary>
        public Option SnakeOil { get; }

        /// <summary>How much toxic buildup succimer clears in a day, on top of the body's own clearing.</summary>
        public Option SuccimerPerDay { get; }

        /// <summary>How much toxic buildup vitamin C clears in a day, on top of the body's own clearing.</summary>
        public Option VitaminCPerDay { get; }

        /// <summary>Every option but <see cref="Resistance"/>.</summary>
        public IReadOnlyList<Option> All => all;

        public void Reset()
        {
            Resistance = true;
            all.ForEach(option => option.Reset());
        }

        // A drug slows recovery too, so one that stopped a disease completely would stop that as well.
        private Option AddSlowing(string name, double normal, Option? limit = null) =>
            Add(name, OptionUnit.Percent, normal, 0, 95, 1, limit);

        private Option AddDays(string name, double normal) => Add(name, OptionUnit.Days, normal, 0.5, 10, 0.5);

        private Option Add(string name, OptionUnit unit, double normal, double min, double max, double step, Option? limit = null)
        {
            var option = new Option(name, unit, normal, min, max, step, limit);
            all.Add(option);
            return option;
        }
    }
}
