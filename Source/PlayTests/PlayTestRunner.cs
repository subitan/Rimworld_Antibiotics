using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Verse;

namespace Antibiotics.PlayTests
{
    /// <summary>
    /// Runs every <see cref="PlayTestAttribute"/> method once a colony has started. Writes a line
    /// for each to playtest-results.txt in the save data folder: PASS or FAIL, then DONE at the
    /// end. Then closes the game.
    /// </summary>
    public sealed class PlayTestRunner : GameComponent
    {
        private const string SaveName = "playtest";

        // Static, because loading a game replaces this component.
        private static readonly List<string> Results = new List<string>();
        private static List<(string Name, Action Check)>? afterLoading;
        private static bool done;

        /// <remarks>The game needs this signature.</remarks>
        public PlayTestRunner(Verse.Game game)
        {
        }

        public override void GameComponentUpdate()
        {
            if (done || Current.ProgramState != ProgramState.Playing || LongEventHandler.AnyEventNowOrWaiting)
            {
                return;
            }

            if (afterLoading == null)
            {
                afterLoading = RunTests();
                WriteResults();
                GameDataSaveLoader.SaveGame(SaveName);
                GameDataSaveLoader.LoadGame(SaveName);
                return;
            }

            done = true;
            foreach (var (name, check) in afterLoading)
            {
                Run(name, check);
            }

            Results.Add("DONE");
            WriteResults();
            Root.Shutdown();
        }

        private static void WriteResults() =>
            File.WriteAllLines(Path.Combine(GenFilePaths.SaveDataFolderPath, "playtest-results.txt"), Results);

        private static List<(string Name, Action Check)> RunTests()
        {
            var tests = typeof(PlayTestRunner).Assembly.GetTypes()
                .SelectMany(type => type.GetMethods(BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic))
                .Where(method => method.IsDefined(typeof(PlayTestAttribute)))
                .OrderBy(method => method.ReturnType == typeof(Action)) // Those last, so the others can't undo what they set up.
                .ThenBy(method => method.Name);

            var afterLoading = new List<(string Name, Action Check)>();
            foreach (var test in tests)
            {
                var name = test.DeclaringType!.Name + "." + test.Name;
                if (!test.IsStatic)
                {
                    Fail(name, new Exception("a test has to be static"));
                    continue;
                }

                if (test.ReturnType != typeof(Action))
                {
                    Run(name, () => test.Invoke(null, null));
                    continue;
                }

                try
                {
                    afterLoading.Add((name, (Action)test.Invoke(null, null)!));
                }
                catch (Exception e)
                {
                    Fail(name, e);
                }
            }

            return afterLoading;
        }

        private static void Run(string name, Action test)
        {
            try
            {
                test();
                Results.Add("PASS " + name);
            }
            catch (Exception e)
            {
                Fail(name, e);
            }
        }

        private static void Fail(string name, Exception e)
        {
            var cause = e is TargetInvocationException { InnerException: { } inner } ? inner : e;
            Results.Add($"FAIL {name}: {cause.GetType().Name}: {cause.Message}".Replace('\r', ' ').Replace('\n', ' '));
        }
    }
}
