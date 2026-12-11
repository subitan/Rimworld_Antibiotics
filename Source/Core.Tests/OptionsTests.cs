using System.Linq;
using NUnit.Framework;

namespace Antibiotics.Core.Tests
{
    public sealed class OptionsTests
    {
        private Options options = new Options();

        [SetUp]
        public void UseDefaults() => options = new Options();

        [TestCase(25, 25)]
        [TestCase(25.4, 25)]
        [TestCase(25.6, 26)]
        [TestCase(-5, 0)]
        [TestCase(96, 95)]
        [TestCase(double.NegativeInfinity, 0)]
        [TestCase(double.PositiveInfinity, 95)]
        [TestCase(double.NaN, 20)]
        public void A_value_is_rounded_and_kept_in_range(double set, double expected)
        {
            options.Penicillin.Value = 50;
            options.Penicillin.Value = set;
            Assert.That(options.Penicillin.Value, Is.EqualTo(expected));
        }

        [TestCase(3.3, 3.5)]
        [TestCase(3.2, 3)]
        [TestCase(0, 0.5)]
        public void A_value_is_rounded_to_its_own_step(double set, double expected)
        {
            options.Mechanites.Value = set;
            Assert.That(options.Mechanites.Value, Is.EqualTo(expected));
        }

        [Test]
        public void There_are_twenty_two_options_with_resistance() =>
            Assert.That(options.All, Has.Count.EqualTo(21));

        [Test]
        public void Succimer_clears_sixteen_percent_of_toxic_buildup_a_day()
        {
            Assert.That(options.SuccimerPerDay.Name, Is.EqualTo("succimerPerDay"));
            Assert.That(options.SuccimerPerDay.Unit, Is.EqualTo(OptionUnit.Percent));
            Assert.That(options.SuccimerPerDay.Default, Is.EqualTo(16));
            Assert.That(options.SuccimerPerDay.Min, Is.EqualTo(0));
            Assert.That(options.SuccimerPerDay.Max, Is.EqualTo(100));
            Assert.That(options.SuccimerPerDay.Step, Is.EqualTo(1));
        }

        [Test]
        public void Vitamin_c_clears_four_percent_of_toxic_buildup_a_day()
        {
            Assert.That(options.VitaminCPerDay.Name, Is.EqualTo("vitaminCPerDay"));
            Assert.That(options.VitaminCPerDay.Unit, Is.EqualTo(OptionUnit.Percent));
            Assert.That(options.VitaminCPerDay.Default, Is.EqualTo(4));
            Assert.That(options.VitaminCPerDay.Min, Is.EqualTo(0));
            Assert.That(options.VitaminCPerDay.Max, Is.EqualTo(100));
            Assert.That(options.VitaminCPerDay.Step, Is.EqualTo(1));
        }

        [Test]
        public void Names_are_unique() =>
            Assert.That(options.All.Select(option => option.Name), Is.Unique);

        [Test]
        public void Every_default_is_a_value_that_can_be_set()
        {
            foreach (var option in options.All)
            {
                option.Value = option.Min;
                option.Value = option.Default;
                Assert.That(option.Value, Is.EqualTo(option.Default), option.Name);
            }
        }

        [Test]
        public void Every_step_can_be_set()
        {
            foreach (var option in options.All)
            {
                for (var value = option.Min; value <= option.Max; value += option.Step)
                {
                    option.Value = value;
                    Assert.That(option.Value, Is.EqualTo(value), option.Name);
                }

                Assert.That(option.Value, Is.EqualTo(option.Max), option.Name);
            }
        }

        [Test]
        public void Reset_restores_every_default()
        {
            options.Resistance = false;
            foreach (var option in options.All)
            {
                option.Value = option.Max;
            }

            options.Reset();

            Assert.That(options.Resistance);
            Assert.That(options.All.Select(option => option.Value), Is.EqualTo(options.All.Select(option => option.Default)));
        }

        [Test]
        public void A_change_applies_to_doses_already_counted()
        {
            var pressure = new ResistancePressure(options, 80);
            options.MaxChance.Value = 30;
            Assert.That(pressure.Chance, Is.EqualTo(0.15).Within(1e-9));
            options.DosesBeforeResistance.Value = 0;
            options.DosesAtMaxChance.Value = 160;
            Assert.That(pressure.Chance, Is.EqualTo(0.15).Within(1e-9));
            options.DosesAtMaxChance.Value = 50;
            Assert.That(pressure.Chance, Is.EqualTo(0.3).Within(1e-9));
        }

        [TestCase(99, 0)]
        [TestCase(100, 0)]
        [TestCase(101, 0.15)]
        [TestCase(500, 0.15)]
        public void If_the_most_is_below_the_least_the_chance_jumps(double doses, double chance)
        {
            options.DosesBeforeResistance.Value = 100;
            options.DosesAtMaxChance.Value = 50;
            Assert.That(new ResistancePressure(options, doses).Chance, Is.EqualTo(chance).Within(1e-9));
        }

        [TestCase(30, 35, 30)]
        [TestCase(30, 10, 10)]
        public void A_drug_works_no_better_on_a_resistant_strain(double resistant, double normal, double effective)
        {
            options.TetracyclineResistant.Value = resistant;
            options.Tetracycline.Value = normal;
            Assert.That(options.TetracyclineResistant.EffectiveValue, Is.EqualTo(effective));
            Assert.That(options.TetracyclineResistant.Value, Is.EqualTo(resistant));
            Assert.That(options.Tetracycline.EffectiveValue, Is.EqualTo(normal));
        }

        [Test]
        public void Needless_doses_count_as_much_as_chosen()
        {
            options.NeedlessDoseWeight.Value = 1.5;
            var pressure = new ResistancePressure(options);
            pressure.AddDose(needed: false);
            Assert.That(pressure.Doses, Is.EqualTo(1.5));
        }

        [Test]
        public void Doses_fade_as_fast_as_chosen()
        {
            options.YearsToHalve.Value = 2;
            var pressure = new ResistancePressure(options, 80);
            pressure.Fade(2);
            Assert.That(pressure.Doses, Is.EqualTo(40).Within(1e-9));
        }

        [Test]
        public void Without_resistance_doses_do_not_count_but_still_fade()
        {
            var pressure = new ResistancePressure(options, 80);
            options.Resistance = false;
            Assert.That(pressure.Chance, Is.Zero);
            pressure.AddDose(needed: true);
            Assert.That(pressure.Doses, Is.EqualTo(80));
            pressure.Fade(1);
            Assert.That(pressure.Doses, Is.EqualTo(40).Within(1e-9));
            options.Resistance = true;
            Assert.That(pressure.Chance, Is.EqualTo(0.015).Within(1e-9));
        }
    }
}
