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

        private bool announced;

        /// <remarks>The game makes one for each saved game, and needs this signature to do it.</remarks>
        public ResistanceTracker(Verse.Game game)
        {
        }

        /// <summary>The current game's, or null if there's no game.</summary>
        public static ResistanceTracker? Current => Verse.Current.Game?.GetComponent<ResistanceTracker>();

        public ResistancePressure Pressure { get; private set; } = new ResistancePressure(AntibioticsMod.Options);

        public override void FinalizeInit()
        {
            // Changing the language reloads all the game's data, without the options.
            DefOptions.Apply(AntibioticsMod.Options);
        }

        public override void GameComponentTick()
        {
            if (Find.TickManager.TicksGame % GenDate.TicksPerDay == 0)
            {
                Pressure.Fade(YearsPerDay);
            }
        }

        /// <summary>Sends the player a letter about a resistant disease, if it's the first.</summary>
        public void AnnounceResistance(Pawn pawn, HediffDef disease)
        {
            if (announced || !PawnUtility.ShouldSendNotificationAbout(pawn))
            {
                return;
            }

            announced = true;
            Find.LetterStack.ReceiveLetter(
                "Antibiotics_ResistantLetterLabel".Translate(),
                "Antibiotics_ResistantLetterText".Translate(pawn.LabelShortCap, disease.label),
                LetterDefOf.NegativeEvent,
                pawn);
        }

        public override void ExposeData()
        {
            Scribe_Values.Look(ref announced, "announced");
            var doses = Pressure.Doses;
            Scribe_Values.Look(ref doses, "doses");
            if (Scribe.mode == LoadSaveMode.LoadingVars)
            {
                Pressure = new ResistancePressure(AntibioticsMod.Options, doses);
            }
        }
    }
}
