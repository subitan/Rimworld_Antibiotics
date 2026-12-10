using System;

namespace Antibiotics.PlayTests
{
    internal static class Check
    {
        public static void Equal(double expected, double actual, double tolerance = 0, string what = "")
        {
            if (!(Math.Abs(expected - actual) <= tolerance))
            {
                throw new Exception($"{what} expected {expected}, but was {actual}".Trim());
            }
        }

        public static void True(bool condition, string what)
        {
            if (!condition)
            {
                throw new Exception("not as expected: " + what);
            }
        }
    }
}
