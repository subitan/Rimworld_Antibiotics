using Verse;

namespace Antibiotics.Game
{
    /// <summary>
    /// The game's comp that lets a drug clear a disease. Being a class of its own lets the mod tell it
    /// from any that the game or other mods add.
    /// </summary>
    public sealed class HediffCompProperties_Clearable : HediffCompProperties_RemoveIfOtherHediff
    {
    }
}
