using System;

namespace Antibiotics.Core
{
    public enum OptionUnit
    {
        Number,
        Percent,
        Days,
        Years,

        /// <summary>A multiple, such as three times as fast.</summary>
        Times,
    }

    /// <summary>A number that the player can change.</summary>
    public sealed class Option
    {
        private readonly Option? limit;
        private double value;

        internal Option(string name, OptionUnit unit, double normal, double min, double max, double step, Option? limit = null)
        {
            Name = name;
            Unit = unit;
            Default = normal;
            Min = min;
            Max = max;
            Step = step;
            this.limit = limit;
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

        /// <summary>
        /// The value that applies in the game: <see cref="Value"/>, or that of the option it can't be
        /// greater than, if that's less.
        /// </summary>
        public double EffectiveValue => limit == null ? value : Math.Min(value, limit.Value);

        public void Reset() => value = Default;
    }
}
