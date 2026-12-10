using System;
using Antibiotics.Core;
using Antibiotics.Game;
using RimWorld;
using Verse;

namespace Antibiotics.PlayTests
{
    internal static class ResistanceTrackerTests
    {
        private static ResistanceTracker Tracker => Current.Game.GetComponent<ResistanceTracker>();

        private static ResistancePressure Pressure => Tracker.Pressure;

        [PlayTest]
        private static void Doses_fade_once_a_day()
        {
            Pressure.AddDose(needed: true);
            var before = Pressure.Doses;

            TickAt(5 * GenDate.TicksPerDay - 1);
            Check.Equal(before, Pressure.Doses);

            TickAt(5 * GenDate.TicksPerDay);
            Check.Equal(before * Math.Pow(0.5, 1 / 60.0), Pressure.Doses, 1e-9);
        }

        [PlayTest]
        private static Action Doses_survive_saving_and_loading()
        {
            Pressure.AddDose(needed: true);
            var tracker = Tracker;
            var doses = Pressure.Doses;
            return () =>
            {
                if (tracker == Tracker)
                {
                    throw new Exception("the game wasn't loaded");
                }

                Check.Equal(doses, Pressure.Doses, 1e-9);
            };
        }

        private static void TickAt(int tick)
        {
            var now = Find.TickManager.TicksGame;
            Find.TickManager.DebugSetTicksGame(tick);
            Tracker.GameComponentTick();
            Find.TickManager.DebugSetTicksGame(now);
        }
    }
}
