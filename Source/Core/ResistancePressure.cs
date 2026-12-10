using System;

namespace Antibiotics.Core
{
    /// <summary>
    /// How much a colony has used its antibiotics, and so how likely a new infection is to resist
    /// them.
    /// </summary>
    public sealed class ResistancePressure
    {
        private const double NeedlessDoseWeight = 3;
        private const double DosesBeforeResistance = 30;
        private const double DosesAtMaxChance = 130;
        private const double MaxChance = 0.15;

        /// <param name="doses">
        /// The count to resume from. A count that makes no sense, as from a damaged save, is
        /// treated as none.
        /// </param>
        public ResistancePressure(double doses = 0)
        {
            var valid = doses >= 0 && !double.IsInfinity(doses);
            Doses = valid ? Math.Min(doses, DosesAtMaxChance) : 0;
        }

        /// <summary>
        /// The doses that still count: weighted, faded with time, and at most what it takes to reach
        /// the greatest chance.
        /// </summary>
        public double Doses { get; private set; }

        /// <summary>The chance, from 0 to 1, that a new bacterial disease is resistant.</summary>
        public double Chance
        {
            get
            {
                var progress = (Doses - DosesBeforeResistance) / (DosesAtMaxChance - DosesBeforeResistance);
                return MaxChance * Math.Max(0, progress);
            }
        }

        /// <summary>
        /// Counts a dose of a drug that bacteria can become resistant to. Luminomycin isn't one.
        /// </summary>
        /// <param name="needed">Whether the patient had anything that the dose could treat.</param>
        public void AddDose(bool needed) =>
            Doses = Math.Min(Doses + (needed ? 1 : NeedlessDoseWeight), DosesAtMaxChance);

        /// <summary>
        /// Forgets doses as time passes: half of them each year, whether or not new ones are taken.
        /// </summary>
        public void Fade(double years)
        {
            if (!(years >= 0)) // Also catches NaN.
            {
                throw new ArgumentOutOfRangeException(nameof(years), years, "Time can't run backwards.");
            }

            Doses *= Math.Pow(0.5, years);
        }

        /// <param name="roll">A random number from 0 up to, but not including, 1.</param>
        public bool StartsResistant(double roll) => roll < Chance;
    }
}
