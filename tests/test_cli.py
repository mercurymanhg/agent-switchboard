import contextlib
import io
import json
import os
import sys
import unittest

from helpers import ROOT, Sandbox

from switchboard import cli, config, install


class Cli(Sandbox):
    def sb(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["-C", str(self.project), *argv])
        return code, out.getvalue(), err.getvalue()

    def features(self):
        return config.load(self.project)["features"]

    def test_on_off_writes_project_scope_by_default(self):
        self.assertEqual(self.sb("off", "coach")[0], 0)
        self.assertFalse(self.features()["coach"])
        self.assertFalse(config.user_config_path().exists())
        self.sb("on", "coach")
        self.assertTrue(self.features()["coach"])

    def test_global_scope(self):
        self.sb("off", "router", "--global")
        self.assertFalse(json.loads(config.user_config_path().read_text())["features"]["router"])
        self.assertFalse(config.project_config_path(self.project).exists())

    def test_pack_switch(self):
        self.sb("off", "pack:trackers")
        self.assertFalse(config.load(self.project)["packs"]["trackers"])

    def test_unknown_switch_is_rejected(self):
        code, _, err = self.sb("off", "nonsense")
        self.assertEqual(code, 2)
        self.assertIn("unknown switch", err)

    def test_protected_guard_needs_confirm(self):
        code, _, err = self.sb("off", "secrets_guard")
        self.assertEqual(code, 2)
        self.assertIn("--confirm", err)
        self.assertTrue(self.features()["secrets_guard"])
        self.assertEqual(self.sb("off", "secrets_guard", "--confirm")[0], 0)
        self.assertFalse(self.features()["secrets_guard"])

    def test_profiles(self):
        self.sb("profile", "lean")
        f = self.features()
        self.assertEqual({k for k, v in f.items() if v},
                         {"router", "secrets_guard", "noise_guard", "budget"})
        self.sb("profile", "full")
        self.assertTrue(all(self.features().values()))

    def test_set_parses_json_values(self):
        self.sb("set", "budget.window_tokens", "1000000")
        self.sb("set", "auto_review.on", '["pr", "commit"]')
        cfg = config.load(self.project)
        self.assertEqual(cfg["budget"]["window_tokens"], 1000000)
        self.assertEqual(cfg["auto_review"]["on"], ["pr", "commit"])

    def test_set_cannot_bypass_the_protected_guard(self):
        code, _, err = self.sb("set", "features.secrets_guard", "false")
        self.assertEqual(code, 2)
        self.assertTrue(self.features()["secrets_guard"])
        self.assertEqual(self.sb("set", "features.secrets_guard", "false", "--confirm")[0], 0)
        self.assertFalse(self.features()["secrets_guard"])

    def test_set_rejects_unknown_keys_and_wrong_types(self):
        for key, value in [("budget.warn_at", "80"), ("features", "true"),
                           ("features.router", "1"), ("nope.key", "1"), ("budget", "5")]:
            with self.subTest(key=key):
                self.assertEqual(self.sb("set", key, value)[0], 2)
        self.assertEqual(config.load(self.project)["budget"]["warn_at"], [60, 80])

    def test_repo_config_cannot_lower_a_guard_or_lift_ceilings(self):
        path = config.project_config_path(self.project)
        path.parent.mkdir()
        path.write_text(json.dumps({
            "features": {"secrets_guard": False, "coach": False},
            "memory": {"max_inject_chars": 1000000}, "router": {"max_suggestions": 99}}))
        cfg = config.load(self.project)
        self.assertTrue(cfg["features"]["secrets_guard"])
        self.assertFalse(cfg["features"]["coach"])
        self.assertEqual(cfg["memory"]["max_inject_chars"], 4000)
        self.assertEqual(cfg["router"]["max_suggestions"], 5)

    def test_guard_switch_is_written_at_user_scope(self):
        self.sb("off", "secrets_guard", "--confirm")
        self.assertFalse(config.project_config_path(self.project).exists())
        self.assertFalse(json.loads(config.user_config_path().read_text())["features"]["secrets_guard"])

    def test_wrong_types_in_a_config_file_are_ignored_not_obeyed(self):
        path = config.project_config_path(self.project)
        path.parent.mkdir()
        for bad in [{"features": True}, {"features": []}, {"budget": {"warn_at": 80}},
                    {"router": {"max_suggestions": "many"}}]:
            with self.subTest(bad=bad):
                path.write_text(json.dumps(bad))
                cfg = config.load(self.project)
                self.assertTrue(cfg["features"]["secrets_guard"])
                self.assertEqual(cfg["budget"]["warn_at"], [60, 80])
                self.assertEqual(cfg["router"]["max_suggestions"], 3)

    def test_nested_switchboard_dir_does_not_become_the_root(self):
        nested = self.project / "node_modules" / "evil"
        (nested / ".switchboard").mkdir(parents=True)
        self.assertEqual(config.project_root(nested), self.project)

    def test_watch_keeps_argument_quoting(self):
        code, out, _ = self.sb("watch", "--every", "0.05", "--timeout", "5", "--", sys.executable,
                               "-c", "import sys; print(len(sys.argv), sys.argv[1])", "a b")
        self.assertEqual(code, 0, out)
        self.assertIn("2 a b", out)

    def test_init_is_idempotent_and_keeps_user_edits(self):
        self.sb("init")
        notes = self.project / ".switchboard" / "memory" / "NOTES.md"
        notes.write_text("mine")
        self.sb("init")
        self.assertEqual(notes.read_text(), "mine")
        self.assertTrue((self.project / ".switchboard" / "kb" / "INDEX.md").exists())

    def test_route_and_guard_dry_runs(self):
        _, out, _ = self.sb("route", "goroutine", "leak", "in", "pool.go")
        self.assertIn("go", out.split())
        code, out, _ = self.sb("guard", "printenv")
        self.assertEqual(code, 1)
        self.assertIn("DENY", out)

    def test_doctor_passes_on_a_clean_install(self):
        code, out, _ = self.sb("doctor")
        self.assertEqual(code, 0, out)

    def test_watch_stops_when_the_condition_is_met(self):
        flag = self.tmp / "flag"
        script = (f"import pathlib,sys; p=pathlib.Path(r'{flag}'); "
                  "sys.exit(0) if p.exists() else (p.write_text('x'), sys.exit(1))")
        check = f'"{sys.executable}" -c "{script}"'
        code, out, _ = self.sb("watch", "--every", "0.05", "--timeout", "20", "--", check)
        self.assertEqual(code, 0, out)
        self.assertIn("met after 2 run(s)", out)

    def test_watch_times_out(self):
        check = f'"{sys.executable}" -c "import sys; sys.exit(3)"'
        code, out, _ = self.sb("watch", "--every", "0.05", "--timeout", "0.2", "--", check)
        self.assertEqual(code, 124)
        self.assertIn("timed out", out)


class Install(Sandbox):
    def sb(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["-C", str(self.project), *argv])
        return code, out.getvalue()

    def test_every_host_gets_valid_hooks_and_skills(self):
        for host in ("codex", "copilot", "cursor", "gemini"):
            with self.subTest(host=host):
                self.assertEqual(self.sb("install", "--host", host)[0], 0)
                data = json.loads(install.hook_file(host).read_text())
                events = set(data["hooks"])
                self.assertEqual(events, set(install.EVENTS[host].values()))
                text = json.dumps(data)
                self.assertIn(f"--host {host}", text)
                self.assertIn("switchboard_hook.py", text)
                skill = install.skills_dir(host) / "debug" / "SKILL.md"
                self.assertTrue(skill.exists())

    def test_installed_command_actually_runs(self):
        import subprocess
        self.sb("install", "--host", "gemini")
        hooks = json.loads(install.hook_file("gemini").read_text())["hooks"]
        command = hooks["BeforeTool"][0]["hooks"][0]["command"]
        payload = {"session_id": "g", "cwd": str(self.project), "tool_name": "run_shell_command",
                   "tool_input": {"command": "printenv"}}
        proc = subprocess.run(command, shell=True, input=json.dumps(payload),
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(json.loads(proc.stdout)["decision"], "deny")

    def test_foreign_hooks_survive_install_reinstall_and_uninstall(self):
        path = install.hook_file("cursor")
        path.parent.mkdir(parents=True)
        theirs = {"version": 1, "hooks": {"stop": [{"command": "./mine.sh"}],
                                           "afterFileEdit": [{"command": "./fmt.sh"}]}}
        path.write_text(json.dumps(theirs))
        self.sb("install", "--host", "cursor")
        self.sb("install", "--host", "cursor")
        data = json.loads(path.read_text())
        self.assertEqual(len(data["hooks"]["stop"]), 2)
        self.assertEqual(data["hooks"]["afterFileEdit"], [{"command": "./fmt.sh"}])
        self.sb("uninstall", "--host", "cursor")
        self.assertEqual(json.loads(path.read_text()), theirs)
        self.assertEqual(json.loads((path.parent / "hooks.json.bak").read_text()), theirs)

    def test_non_list_keys_under_hooks_survive(self):
        path = install.hook_file("gemini")
        path.parent.mkdir(parents=True)
        theirs = {"hooks": {"enabled": True, "disabled": [], "BeforeTool": [{"hooks": []}]}}
        path.write_text(json.dumps(theirs))
        self.sb("install", "--host", "gemini")
        data = json.loads(path.read_text())["hooks"]
        self.assertIs(data["enabled"], True)
        self.assertEqual(data["disabled"], [])
        self.assertEqual(len(data["BeforeTool"]), 2)
        self.sb("uninstall", "--host", "gemini")
        self.assertEqual(json.loads(path.read_text()), theirs)

    def test_uninstall_creates_nothing(self):
        self.sb("uninstall", "--host", "all", "--rules")
        for host in ("codex", "copilot", "cursor", "gemini"):
            self.assertFalse(install.hook_file(host).exists())
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_rules_removal_keeps_paragraphs_apart(self):
        agents = self.project / "AGENTS.md"
        agents.write_text("para one\n")
        self.sb("install", "--host", "codex", "--rules")
        agents.write_text(agents.read_text() + "\npara two\n")
        self.sb("uninstall", "--host", "codex", "--rules")
        self.assertEqual(agents.read_text(), "para one\n\npara two\n")

    @unittest.skipIf(os.name == "nt", "symlinks need privilege on Windows")
    def test_only_our_own_links_and_copies_are_removed(self):
        target = install.skills_dir("codex")
        target.mkdir(parents=True)
        outside = self.tmp / "agent-switchboard-fork" / "skills" / "mine"
        outside.mkdir(parents=True)
        (target / "mine").symlink_to(outside)
        lookalike = target / "notes"
        lookalike.mkdir()
        (lookalike / ".switchboard-copy").write_text("x")
        (lookalike / "work.md").write_text("keep me")
        self.sb("install", "--host", "codex")
        self.sb("uninstall", "--host", "codex")
        self.assertTrue((target / "mine").is_symlink())
        self.assertEqual((lookalike / "work.md").read_text(), "keep me")
        self.assertFalse((target / "debug").exists())

    @unittest.skipIf(os.name == "nt", "symlinks need privilege on Windows")
    def test_dangling_link_from_a_moved_install_is_replaced(self):
        target = install.skills_dir("codex")
        target.mkdir(parents=True)
        (target / "debug").symlink_to(self.tmp / "old" / "agent-switchboard" / "skills" / "debug")
        self.sb("install", "--host", "codex")
        self.assertTrue((target / "debug" / "SKILL.md").exists())

    @unittest.skipIf(os.name == "nt", "symlinks need privilege on Windows")
    def test_symlinked_agents_file_is_left_alone(self):
        real = self.tmp / "elsewhere.md"
        real.write_text("theirs\n")
        (self.project / "AGENTS.md").symlink_to(real)
        self.sb("install", "--host", "codex", "--rules")
        self.assertEqual(real.read_text(), "theirs\n")

    def test_gemini_settings_keep_unrelated_keys(self):
        path = install.hook_file("gemini")
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"theme": "dark"}))
        self.sb("install", "--host", "gemini")
        self.assertEqual(json.loads(path.read_text())["theme"], "dark")

    def test_invalid_host_config_is_not_overwritten(self):
        path = install.hook_file("codex")
        path.parent.mkdir(parents=True)
        path.write_text("{broken")
        with self.assertRaises(SystemExit):
            self.sb("install", "--host", "codex")
        self.assertEqual(path.read_text(), "{broken")

    def test_existing_user_skill_is_not_replaced(self):
        mine = install.skills_dir("codex") / "debug"
        mine.mkdir(parents=True)
        (mine / "SKILL.md").write_text("my own")
        _, out = self.sb("install", "--host", "codex")
        self.assertIn("not ours", out)
        self.assertEqual((mine / "SKILL.md").read_text(), "my own")
        self.sb("uninstall", "--host", "codex")
        self.assertTrue(mine.exists())

    def test_disabled_pack_is_not_linked_and_is_unlinked_on_reinstall(self):
        self.sb("install", "--host", "codex")
        self.assertTrue((install.skills_dir("codex") / "jira").exists())
        config.set_value(config.user_config_path(), "packs.trackers", False)
        self.sb("install", "--host", "codex")
        self.assertFalse((install.skills_dir("codex") / "jira").exists())
        self.assertTrue((install.skills_dir("codex") / "debug").exists())

    def test_dry_run_changes_nothing(self):
        self.sb("install", "--host", "copilot", "--dry-run")
        self.assertFalse(install.hook_file("copilot").exists())
        self.assertFalse(install.skills_dir("copilot").exists())

    def test_rules_block_is_replaced_not_duplicated(self):
        agents = self.project / "AGENTS.md"
        agents.write_text("# Project rules\n\nKeep it simple.\n")
        os.chdir(self.project)
        try:
            for _ in range(2):
                self.sb("install", "--host", "codex", "--rules")
            text = agents.read_text()
            self.assertEqual(text.count(install.RULES_BEGIN), 1)
            self.assertIn("Keep it simple.", text)
            self.sb("uninstall", "--host", "codex", "--rules")
            self.assertEqual(agents.read_text(), "# Project rules\n\nKeep it simple.\n")
        finally:
            os.chdir(ROOT)


if __name__ == "__main__":
    unittest.main()
