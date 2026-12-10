using System;

namespace Antibiotics.Core
{
    public enum OptionUnit
    {
        Number,
        Percent,
        Days,
        Years,
    }

    /// <summary>A number that the player can change.</summary>
    public sealed class Option
    {
        private double value;

        internal Option(string name, OptionUnit unit, double normal, double min, double max, double step)
        {
            Name = name;
            Unit = unit;
            Default = normal;
            Min = min;
            Max = max;
            Step = step;
            value = normal;
        }

        /// <summary>What the option is called in the player's settings file, so it can't be changed.</summary>
        public string Name { get; }

        public OptionUnit Unit { get; }

        public double Default { get; }

        public double Min { get; }

        public double Max { get; }

        public double Step { get; }

        /// <summary>
        /// Rounds what it's set to to a whole number of steps, from <see cref="Min"/> to
        /// <see cref="Max"/>. NaN sets the default.
        /// </summary>
        public double Value
        {
            get => value;
            set
            {
                var rounded = Math.Round(value / Step) * Step;
                this.value = double.IsNaN(value) ? Default : Math.Min(Math.Max(rounded, Min), Max);
            }
        }

        public void Reset() => value = Default;
    }
}
