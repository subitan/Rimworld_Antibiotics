using System.Linq;
using Verse;

namespace Antibiotics.PlayTests
{
    internal static class Diseases
    {
        /// <summary>Leaves out blood rot without Royalty, the expansion it comes from.</summary>
        public static string[] Installed(params string[] diseases) =>
            diseases.Where(disease => disease != "BloodRot" || ModsConfig.RoyaltyActive).ToArray();
    }
}
