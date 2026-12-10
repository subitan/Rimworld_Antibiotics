using Antibiotics.Core;
using RimWorld;
using Verse;

namespace Antibiotics.Game
{
    /// <summary>
    /// Keeps the player's <see cref="ResistancePressure"/>: saves it with the game, and fades it daily.
    /// </summary>
    public sealed class ResistanceTracker : GameComponent
    {
        private const double YearsPerDay = 1.0 / GenDate.DaysPerYear;

        /// <remarks>The game makes one for each saved game, and needs this signature to do it.</remarks>
        public ResistanceTracker(Verse.Game game)
        {
        }

        public ResistancePressure Pressure { get; private set; } = new ResistancePressure();

        public override void GameComponentTick()
        {
            if (Find.TickManager.TicksGame % GenDate.TicksPerDay == 0)
            {
                Pressure.Fade(YearsPerDay);
            }
        }

        public override void ExposeData()
        {
            var doses = Pressure.Doses;
            Scribe_Values.Look(ref doses, "doses");
            if (Scribe.mode == LoadSaveMode.LoadingVars)
            {
                Pressure = new ResistancePressure(doses);
            }
        }
    }
}
