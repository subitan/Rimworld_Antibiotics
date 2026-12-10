using RimWorld;
using Verse;

namespace Antibiotics.Game
{
    internal static class Colony
    {
        /// <summary>Whether someone lives in the player's colony, as a member, animal, prisoner or guest.</summary>
        public static bool Includes(Pawn pawn) =>
            pawn.Faction == Faction.OfPlayerSilentFail || pawn.HostFaction == Faction.OfPlayerSilentFail;
    }
}
