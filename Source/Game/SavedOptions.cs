using Antibiotics.Core;
using Verse;

namespace Antibiotics.Game
{
    /// <summary>
    /// Keeps the player's <see cref="Core.Options"/> in the game's settings folder. Only the ones
    /// they've changed are written.
    /// </summary>
    public sealed class SavedOptions : ModSettings
    {
        public Options Options { get; } = new Options();

        public override void ExposeData()
        {
            var resistance = Options.Resistance;
            Scribe_Values.Look(ref resistance, "resistance", true);
            Options.Resistance = resistance;

            foreach (var option in Options.All)
            {
                var value = option.Value;
                Scribe_Values.Look(ref value, option.Name, option.Default);
                option.Value = value;
            }
        }
    }
}
