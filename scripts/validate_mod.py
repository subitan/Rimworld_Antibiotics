#!/usr/bin/env python3
"""Static checks for this RimWorld mod. Runs in CI and before a release.

Checks:
  - every XML file under About/, Defs/, Patches/ and Languages/ is well formed
  - About/About.xml has a packageId and supportedVersions, and About/Preview.png exists
  - every texPath resolves under Textures/ (Graphic_StackCount needs a folder of PNGs,
    other graphic classes need <texPath>.png or a folder for Graphic_Random)
  - defNames are unique within the mod
  - with --game-data, every def the mod references exists in the mod or the game's Data folder

Exit status is 0 when there are no errors. Warnings never fail the run.
"""

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

XML_DIRS = ("About", "Defs", "Patches", "Languages")

# Elements whose text is a def reference.
REF_TEXT_FIELDS = {
    "researchPrerequisite", "requiredResearchBuilding", "hediffDef", "tab",
    "soundWorking", "thingDef", "chemical", "addictionHediff", "toleranceChemical",
}
# Elements whose <li> children are def references.
REF_LIST_FIELDS = {"recipeUsers", "prerequisites", "requiredResearchFacilities", "researchPrerequisites"}
# Elements whose child tag names are def references.
REF_TAG_FIELDS = {"costList", "statBases", "statOffsets", "statFactors"}


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)


def parse_all(root, report):
    trees = {}
    for d in XML_DIRS:
        base = root / d
        if not base.is_dir():
            continue
        for f in sorted(base.rglob("*.xml")):
            try:
                trees[f] = ET.parse(f)
            except ET.ParseError as e:
                report.error(f"{f.relative_to(root)}: XML parse error: {e}")
    return trees


def check_about(root, trees, report):
    about = root / "About" / "About.xml"
    tree = trees.get(about)
    if tree is None:
        if not about.exists():
            report.error("About/About.xml is missing")
        return
    meta = tree.getroot()
    if not (meta.findtext("packageId") or "").strip():
        report.error("About/About.xml: <packageId> is missing or empty")
    versions = [li.text.strip() for li in meta.findall("supportedVersions/li") if li.text]
    if not versions:
        report.error("About/About.xml: <supportedVersions> is empty")
    if not (root / "About" / "Preview.png").is_file():
        report.error("About/Preview.png is missing (RimWorld and the Workshop look for the preview there)")


def check_textures(root, defs, report):
    tex = root / "Textures"
    for f, tree in defs.items():
        for gd in tree.getroot().iter("graphicData"):
            path = (gd.findtext("texPath") or "").strip()
            if not path:
                continue
            cls = (gd.findtext("graphicClass") or "Graphic_Single").strip()
            where = f"{f.relative_to(root)}: texPath '{path}'"
            folder = tex / path
            if cls in ("Graphic_StackCount", "Graphic_Random", "Graphic_Appearances"):
                if not folder.is_dir() or not any(folder.glob("*.png")):
                    report.error(f"{where}: {cls} needs a folder of PNGs at Textures/{path}/")
            elif cls == "Graphic_Multi":
                if not (tex / f"{path}_north.png").is_file() and not (tex / f"{path}_south.png").is_file():
                    report.error(f"{where}: Graphic_Multi needs Textures/{path}_north.png / _south.png etc.")
            elif not (tex / f"{path}.png").is_file():
                report.error(f"{where}: Textures/{path}.png not found")
    if tex.is_dir():
        for stray in sorted(tex.glob("*.png")):
            report.warn(f"Textures/{stray.name} sits at the top of Textures/ and no def can use it as a thing graphic")


def collect_names(trees):
    """Map (def type, name) for defNames and abstract Name= attributes."""
    def_names, parent_names = {}, set()
    for f, tree in trees.items():
        for node in tree.getroot():
            if not isinstance(node.tag, str):
                continue
            name = node.get("Name")
            if name:
                parent_names.add(name)
            dn = node.findtext("defName")
            if dn:
                def_names.setdefault(dn.strip(), []).append((node.tag, f))
    return def_names, parent_names


def load_game_names(game_data):
    def_names, parent_names = set(), set()
    for f in Path(game_data).rglob("Defs/**/*.xml"):
        try:
            tree = ET.parse(f)
        except ET.ParseError:
            continue
        dn, pn = collect_names({f: tree})
        def_names.update(dn)
        parent_names.update(pn)
    return def_names, parent_names


def iter_refs(tree):
    for el in tree.getroot().iter():
        if el.get("ParentName"):
            yield "ParentName", el.get("ParentName")
        tag = el.tag
        if tag in REF_TEXT_FIELDS and el.text and el.text.strip() and len(el) == 0:
            yield tag, el.text.strip()
        elif tag in REF_LIST_FIELDS:
            for li in el.findall("li"):
                if li.text and li.text.strip():
                    yield tag, li.text.strip()
        elif tag in REF_TAG_FIELDS:
            for child in el:
                if isinstance(child.tag, str):
                    yield tag, child.tag


def check_defs(root, defs, game_data, report):
    def_names, parent_names = collect_names(defs)
    for name, where in def_names.items():
        types = [t for t, _ in where]
        dupes = {t for t in types if types.count(t) > 1}
        for t in dupes:
            files = ", ".join(str(f.relative_to(root)) for tt, f in where if tt == t)
            report.error(f"duplicate {t} defName '{name}' in {files}")

    if not game_data:
        return
    game_defs, game_parents = load_game_names(game_data)
    if not game_defs:
        report.error(f"--game-data {game_data}: no Defs found")
        return
    all_defs = set(def_names) | game_defs
    all_parents = parent_names | game_parents
    for f, tree in defs.items():
        for field, ref in iter_refs(tree):
            known = all_parents if field == "ParentName" else all_defs
            if ref not in known:
                report.error(f"{f.relative_to(root)}: {field} '{ref}' not found in the mod or {game_data}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod-root", default=Path(__file__).resolve().parent.parent, type=Path)
    ap.add_argument("--game-data", type=Path, help="RimWorld's Data folder, to check def references")
    args = ap.parse_args()

    root = args.mod_root.resolve()
    report = Report()
    trees = parse_all(root, report)
    defs = {f: t for f, t in trees.items() if f.is_relative_to(root / "Defs")}
    check_about(root, trees, report)
    check_textures(root, defs, report)
    check_defs(root, defs, args.game_data, report)

    for w in report.warnings:
        print(f"warning: {w}")
    for e in report.errors:
        print(f"error: {e}")
    print(f"{len(trees)} XML files checked: {len(report.errors)} errors, {len(report.warnings)} warnings")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
