"""The shipped content is part of the product: lint skills, agents, routes and manifests."""
import json
import re
import unittest

from helpers import ROOT

SKILLS = sorted(p.parent for p in ROOT.glob("skills/*/SKILL.md"))
AGENTS = sorted(ROOT.glob("agents/*.md"))
ROUTES = json.loads((ROOT / "switchboard" / "routes.json").read_text(encoding="utf-8"))
PACKS = {"core", "quality", "experts", "delivery", "trackers", "languages"}


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    assert match, f"{path}: no frontmatter"
    fields = dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
    return {k.strip(): v.strip() for k, v in fields.items()}, match.group(2)


class Skills(unittest.TestCase):
    def test_there_are_skills(self):
        self.assertGreaterEqual(len(SKILLS), 40)

    def test_frontmatter_is_portable(self):
        for skill in SKILLS:
            with self.subTest(skill=skill.name):
                fields, body = frontmatter(skill / "SKILL.md")
                self.assertEqual(set(fields), {"name", "description"})
                self.assertEqual(fields["name"], skill.name)
                self.assertRegex(skill.name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
                # Every description is always in context, so it has a hard budget.
                self.assertLessEqual(len(fields["description"]), 220)
                self.assertIn("Use when", fields["description"])
                self.assertNotRegex(fields["description"], r"[:\"]")
                self.assertLessEqual(len(body.splitlines()), 130)

    def test_every_skill_is_routable_and_every_route_resolves(self):
        routed = {r["skill"] for r in ROUTES}
        self.assertEqual(routed, {s.name for s in SKILLS})

    def test_routes_are_well_formed(self):
        for route in ROUTES:
            with self.subTest(skill=route["skill"]):
                self.assertIn(route["pack"], PACKS)
                self.assertTrue(route["hint"])
                self.assertTrue(route["match"])
                for pattern in route["match"]:
                    re.compile(pattern, re.I)

    def test_skills_reference_only_existing_skills_and_agents(self):
        names = {s.name for s in SKILLS} | {a.stem for a in AGENTS}
        for skill in SKILLS:
            text = (skill / "SKILL.md").read_text(encoding="utf-8")
            for ref in re.findall(r"(?:skill|agents?) `([a-z0-9-]+)`", text):
                with self.subTest(skill=skill.name, ref=ref):
                    self.assertIn(ref, names)


class Agents(unittest.TestCase):
    def test_frontmatter(self):
        self.assertGreaterEqual(len(AGENTS), 7)
        for agent in AGENTS:
            with self.subTest(agent=agent.name):
                fields, body = frontmatter(agent)
                self.assertEqual(fields["name"], agent.stem)
                self.assertLessEqual(len(fields["description"]), 220)
                self.assertIn("tools", fields)
                self.assertNotRegex(fields["tools"], r"\b(Edit|Write)\b")
                self.assertTrue(body.strip())


class Manifests(unittest.TestCase):
    def test_versions_and_names_agree(self):
        plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())
        self.assertEqual(plugin["name"], "switchboard")
        self.assertEqual(market["plugins"][0]["name"], plugin["name"])
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")
        self.assertIn(f"## {plugin['version']}", (ROOT / "CHANGELOG.md").read_text())

    def test_plugin_hooks_cover_the_pipeline(self):
        from switchboard import features, hosts
        hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]
        canon = {hosts.CANON[name.lower()] for name in hooks}
        needed = {event for event, steps in features.PIPELINE.items() if steps}
        self.assertEqual(canon, needed)
        for groups in hooks.values():
            for group in groups:
                for hook in group["hooks"]:
                    self.assertIn("${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.cmd", hook["command"])
                    self.assertLessEqual(hook["timeout"], 10)

    def test_readme_lists_every_skill(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for skill in SKILLS:
            with self.subTest(skill=skill.name):
                self.assertIn(f"`{skill.name}`", readme)

    def test_nothing_private_is_shipped(self):
        # Paths and identities from a contributor's machine must not leak into the repo.
        banned = re.compile(r"/Users/|/home/[a-z]|C:\\\\Users", re.I)
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts:
                continue
            if path.suffix not in {".md", ".json", ".py", ".cmd", ".sh", ".ps1", ".yml", ""}:
                continue
            if path.name == "test_package.py":
                continue
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIsNone(banned.search(path.read_text(encoding="utf-8", errors="replace")))


if __name__ == "__main__":
    unittest.main()
