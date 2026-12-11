using Antibiotics.Core;
using Verse;

namespace Antibiotics.Game
{
    /// <summary>How the player sees an option.</summary>
    internal static class OptionText
    {
        public static string Label(Option option) => $"{LabelKey(option).Translate()}: {Value(option, option.Value)}";

        public static string LabelKey(Option option) => "Antibiotics_Option_" + option.Name;

        public static string Value(Option option, double value)
        {
            var number = value.ToString("0.##");
            switch (option.Unit)
            {
                case OptionUnit.Percent:
                    return number + "%";
                case OptionUnit.Days:
                    return Plural("Antibiotics_Days", value, number);
                case OptionUnit.Years:
                    return Plural("Antibiotics_Years", value, number);
                case OptionUnit.Times:
                    return "Antibiotics_Times".Translate(number);
                default:
                    return number;
            }
        }

        private static string Plural(string key, double value, string number) =>
            (value == 1 ? key + "_One" : key).Translate(number);
    }
}
