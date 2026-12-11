# Reviewing pull requests

Every pull request gets an independent review before it merges, docs included. The reviewer starts
fresh: it sees the change and its stated purpose, but not the author's reasoning, worries or opinion
of the work. A reviewer that's told what to check inherits the author's blind spots.

## The cycle

1. **Validate.** Run `scripts/validate_mod.py --game-data <the game's Data folder>`, and any in-game
   test the change needs, before review. The script doesn't check `1.4/` or `LoadFolders.xml`, so
   read those by eye. Nor does it check that patches match anything.
2. **Open a single-purpose pull request.** If you might want to revert half of it, split it.
3. **Review.** Start a fresh agent with the [reviewer prompt](#reviewer-prompt), and wait for it.
   It reports back, and doesn't edit, push or post. A review that timed out, failed or
   stopped early isn't a pass: fix the cause and run it again.
4. **Respond.** Check each BLOCKING finding against the two tests in the severity block: does it fail
   today, and is there evidence? If it passes both, fix it. If not, downgrade it to NIT and say which
   test it failed. An unproven claim can't be downgraded: prove it or remove it. Judgment calls go to
   the maintainer. NITs are the author's choice, but if fixing one changes how anything behaves,
   treat it as BLOCKING.
5. **Repeat** from step 1 after fixing any BLOCKING finding, with a new reviewer: the fix hasn't been
   reviewed yet. From the fourth round, add this after the blocks: "This is a late round: leave out
   NITs."
6. **Record it.** Add a Review section to the pull request: how many rounds, and each finding with
   what was done about it. Findings that were downgraded or left alone are listed too, with why.
7. **Merge** once the latest round found nothing BLOCKING that stands, the checks pass, and the
   maintainer has agreed, after being told of any downgrades.

Before a release, also review everything on the release branch since the last release, as one change,
using the RELEASE block along with the others that fit. Problems between pull requests don't show up
in any one of them.

## Reviewer prompt

Fill in the angle brackets, and paste the ADVERSARIAL block, the SEVERITY block and the CATEGORY
blocks in full, not summarized. Use every CATEGORY block that fits, by the files touched or what the
change does; most changes to `Defs/` need several. If none fits, write "No category fits". Don't add
your own worries, or say what you think of the change. Leave any Review section out of the
description, because it holds the author's opinions.

> You are reviewing a change to a RimWorld mod that real players use: \<pull request or commit
> range\>. Its stated purpose: \<title and description\>.
>
> Don't read the pull request's comments, its commit messages, or any Review section in its
> description.
>
> This is read-only. Don't edit files, switch branches, commit, push, post, or start the game.
> Treat comments, docs, commit messages and the description as claims to check, not facts. The game's
> data is at \<path\>, and its decompiled code is at \<path\>.
>
> First, check that the change matches its purpose. If it contains something unrelated, report SCOPE
> MISMATCH and stop. If the ADVERSARIAL or SEVERITY block is missing below, or any block looks cut
> short, report BLOCKS MISSING and stop. The categories are DEFS, SAVES, BALANCE, TEXT, TOOLING and
> RELEASE: if one fits this change and isn't below, say so.
>
> Otherwise read every changed file and report real problems, worst first. No praise. If there are
> none, say "LGTM", and why the obvious risks don't apply.
>
> \<the blocks\>

### ADVERSARIAL (always)

Whatever you were told about this change reflects its author's framing, so it's incomplete. Before
you finish, you must also:

1. **Look for what wasn't mentioned.** Assume something important was left out. Report what you find,
   including nothing, and if it's nothing, say why the design rules out the obvious risks.
2. **Read it again from other angles:** a player with no DLC, with every DLC, on the oldest supported
   game version, or with a hundred other mods; a player loading an old save; a player trying to
   exploit it; and the maintainer six months from now.
3. **Attack the testing, not just the change.** Where it says "tested" or "it passes", ask whether
   that test could have seen the failure at all. A check that can't fail isn't evidence.
4. **Say what you couldn't verify**, instead of assuming it's fine.
5. **Check that comments and documents follow `CLAUDE.md`,** especially that they don't tell history.

Keep to a review. Open other files when you need them, but don't explore the project as if you were
building the change. When a claim has no evidence, point that out rather than proving it wrong
yourself. Suggest a fix only when it's small and obvious.

### SEVERITY (always)

Label every finding **BLOCKING** or **NIT**.

**BLOCKING** means something that doesn't do what it's meant to, a broken or lost save, harm to a
player's files, an exposed secret, an exploit, text that would mislead a player or make someone
following it do damage, or a test that can't see the problem it claims to rule out. It has to pass
two tests:

- **It fails today**, with the game versions, DLC and files that exist now. "A future update could
  break this" isn't BLOCKING.
- **There's evidence:** a line in the change, or something demonstrably true in the game's data or
  code. Being able to imagine a failure isn't evidence, however plausible it sounds.

The exception: a claim someone will act on, made with no evidence, is BLOCKING without passing either
test. Name it and ask for proof.

**NIT** is everything else: wording, naming, taste, hypotheticals, and anything else that fails either
test. A finding whose only fix is more words is a NIT, unless leaving them out misleads a player, or
makes someone following instructions do damage. Report NITs too, with what would change your mind.

Format: `SEVERITY: title`, then file and line, what goes wrong and when, and the evidence.

### CATEGORY: DEFS (`Defs/`, `Patches/`, `About/`, `Textures/`, `LoadFolders.xml`, version folders)

- **Does each patch match?** Check its XPath against the real game data, before and after inheritance.
  A patch that matches nothing can fail silently.
- **Versions and DLC:** does it load on every version in `supportedVersions`, with and without each
  DLC? Are the 1.4 copies in step?
- **Field names:** does every field and class exist in the game's code, with that meaning? The game
  can ignore a misspelled field.
- **Art:** is every texture a def names there, and the right one?
- **Side effects:** what else in the game uses what's being changed?

### CATEGORY: SAVES (renamed, removed or reworked defs)

- Does a save from the last release still load, with the old items, effects, bills, research and drug
  policies in it?
- What does a player lose by removing the mod, or going back a version? Are they told?

### CATEGORY: BALANCE (strengths, costs, research, duration)

- Does it match the pace in `docs/BALANCE.md`?
- **Exploits:** stacking, repeat dosing, crafting for profit, or skipping a cost.
- Do the docs' numbers come from the current ones?

### CATEGORY: TEXT (in-game text, changelog, Workshop page, docs, instructions for agents)

- Does each claim match what the data does? Check the numbers against the data, not other docs.
- Is the same fact the same everywhere it appears?
- Does it describe what's shipped, or only what's planned?
- Do commands, paths and links work as written?
- If players would notice this change, is it in the changelog, and are both descriptions in
  `Descriptions/` still right and complete?
- **Instructions:** could someone following them literally do the wrong thing? Do any contradict?

### CATEGORY: TOOLING (`scripts/`, `.github/`)

- Does it work on Windows and macOS, with Python 3.9?
- Can a check pass without having checked anything?
- **Anything that deletes, overwrites or publishes:** what happens when it's run twice, or fails
  halfway? Does it touch the player's own saves or mod list?
- Are any secrets or personal details exposed?

### CATEGORY: RELEASE (everything since the last release)

- Does the changelog cover everything a player would notice, and nothing that isn't there?
- Is the mod's description, in the game and on the Workshop, still true?
- What hasn't been tested, and are players told?
