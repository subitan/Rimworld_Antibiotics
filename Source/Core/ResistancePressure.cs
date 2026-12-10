using System;

namespace Antibiotics.Core
{
    /// <summary>
    /// How much a colony has used its antibiotics, and so how likely a new infection is to resist
    /// them.
    /// </summary>
    public sealed class ResistancePressure
    {
        private readonly Options options;

        /// <param name="doses">
        /// The count to resume from. A count that makes no sense, as from a damaged save, is
        /// treated as none.
        /// </param>
        public ResistancePressure(Options options, double doses = 0)
        {
            this.options = options;
            var valid = doses >= 0 && !double.IsInfinity(doses);
            Doses = valid ? Math.Min(doses, MostDoses) : 0;
        }

        /// <summary>
        /// The doses that still count: weighted, faded with time, and at most what it takes to reach
        /// the greatest chance.
        /// </summary>
        public double Doses { get; private set; }

        // More than it takes to have any chance, whatever the options say.
        private double MostDoses =>
            Math.Max(options.DosesAtMaxChance.Value, options.DosesBeforeResistance.Value + 1);

        /// <summary>The chance, from 0 to 1, that a new bacterial disease is resistant.</summary>
        public double Chance
        {
            get
            {
                if (!options.Resistance)
                {
                    return 0;
                }

                var threshold = options.DosesBeforeResistance.Value;
                var progress = (Doses - threshold) / (MostDoses - threshold);
                return options.MaxChance.Value / 100 * Math.Min(Math.Max(0, progress), 1);
            }
        }

        /// <summary>
        /// Counts a dose of a drug that bacteria can become resistant to, unless resistance is off.
        /// Luminomycin isn't one.
        /// </summary>
        /// <param name="needed">Whether the patient had anything that the dose could treat.</param>
        public void AddDose(bool needed)
        {
            if (options.Resistance)
            {
                Doses = Math.Min(Doses + (needed ? 1 : options.NeedlessDoseWeight.Value), MostDoses);
            }
        }

        /// <summary>
        /// Forgets doses as time passes: half of them every so often, whether or not
        /// new ones are taken.
        /// </summary>
        public void Fade(double years)
        {
            if (!(years >= 0)) // Also catches NaN.
            {
                throw new ArgumentOutOfRangeException(nameof(years), years, "Time can't run backwards.");
            }

            Doses *= Math.Pow(0.5, years / options.YearsToHalve.Value);
        }

        /// <param name="roll">A random number from 0 up to, but not including, 1.</param>
        public bool StartsResistant(double roll) => roll < Chance;
    }
}
