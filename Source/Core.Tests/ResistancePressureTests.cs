using System;
using NUnit.Framework;

namespace Antibiotics.Core.Tests
{
    public sealed class ResistancePressureTests
    {
        private const double Tolerance = 1e-9;

        [Test]
        public void Starts_with_no_doses() =>
            Assert.That(new ResistancePressure().Doses, Is.Zero);

        [Test]
        public void A_needed_dose_counts_once()
        {
            var pressure = new ResistancePressure();
            pressure.AddDose(needed: true);
            Assert.That(pressure.Doses, Is.EqualTo(1));
        }

        [Test]
        public void A_needless_dose_counts_three_times()
        {
            var pressure = new ResistancePressure();
            pressure.AddDose(needed: false);
            Assert.That(pressure.Doses, Is.EqualTo(3));
        }

        [Test]
        public void Doses_add_up()
        {
            var pressure = new ResistancePressure(10);
            pressure.AddDose(needed: true);
            pressure.AddDose(needed: false);
            Assert.That(pressure.Doses, Is.EqualTo(14));
        }

        [TestCase(128, true, 129)]
        [TestCase(129, true, 130)]
        [TestCase(130, true, 130)]
        [TestCase(127, false, 130)]
        [TestCase(128, false, 130)]
        public void Doses_stop_counting_at_130(double before, bool needed, double after)
        {
            var pressure = new ResistancePressure(before);
            pressure.AddDose(needed);
            Assert.That(pressure.Doses, Is.EqualTo(after));
        }

        [Test]
        public void Resumes_from_130_at_most() =>
            Assert.That(new ResistancePressure(131).Doses, Is.EqualTo(130));

        [TestCase(0, 0)]
        [TestCase(29, 0)]
        [TestCase(30, 0)]
        [TestCase(80, 0.075)]
        [TestCase(130, 0.15)]
        [TestCase(131, 0.15)]
        [TestCase(1_000_000, 0.15)]
        public void Chance_rises_after_30_doses_to_15_percent_at_130(double doses, double chance) =>
            Assert.That(new ResistancePressure(doses).Chance, Is.EqualTo(chance).Within(Tolerance));

        [TestCase(0, 80)]
        [TestCase(1, 40)]
        [TestCase(2, 20)]
        [TestCase(0.5, 56.568542494923804)]
        public void Halves_each_year(double years, double doses)
        {
            var pressure = new ResistancePressure(80);
            pressure.Fade(years);
            Assert.That(pressure.Doses, Is.EqualTo(doses).Within(Tolerance));
        }

        [Test]
        public void Fading_in_small_steps_is_the_same_as_all_at_once()
        {
            var pressure = new ResistancePressure(80);
            for (var day = 0; day < 60; day++)
            {
                pressure.Fade(1 / 60.0);
            }

            Assert.That(pressure.Doses, Is.EqualTo(40).Within(1e-6));
        }

        [TestCase(-1)]
        [TestCase(double.NaN)]
        public void Fading_cannot_run_backwards(double years)
        {
            var pressure = new ResistancePressure(80);
            Assert.Throws<ArgumentOutOfRangeException>(() => pressure.Fade(years));
            Assert.That(pressure.Doses, Is.EqualTo(80));
        }

        // Odds at 80 doses are 7.5%.
        [TestCase(0, true)]
        [TestCase(0.0749, true)]
        [TestCase(0.0751, false)]
        [TestCase(0.9999, false)]
        public void A_roll_under_the_chance_is_resistant(double roll, bool resistant) =>
            Assert.That(new ResistancePressure(80).StartsResistant(roll), Is.EqualTo(resistant));

        [Test]
        public void No_roll_is_resistant_while_there_is_no_chance() =>
            Assert.That(new ResistancePressure(30).StartsResistant(0), Is.False);

        // A damaged or hand-edited save shouldn't break the colony.
        [TestCase(-5)]
        [TestCase(double.NaN)]
        [TestCase(double.PositiveInfinity)]
        public void A_nonsense_count_is_treated_as_none(double doses) =>
            Assert.That(new ResistancePressure(doses).Doses, Is.Zero);
    }
}
