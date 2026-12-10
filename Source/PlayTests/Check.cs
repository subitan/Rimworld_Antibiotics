using System;

namespace Antibiotics.PlayTests
{
    internal static class Check
    {
        public static void Equal(double expected, double actual, double tolerance = 0)
        {
            if (!(Math.Abs(expected - actual) <= tolerance))
            {
                throw new Exception($"expected {expected}, but was {actual}");
            }
        }
    }
}
