using System;

namespace Antibiotics.PlayTests
{
    /// <summary>
    /// Marks a static method as a test, which fails by throwing. If it returns an
    /// <see cref="Action"/>, that runs after the game has been saved and loaded.
    /// </summary>
    [AttributeUsage(AttributeTargets.Method)]
    public sealed class PlayTestAttribute : Attribute
    {
    }
}
