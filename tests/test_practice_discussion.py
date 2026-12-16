"""用临时仓库验证真实读写、并发冲突和失败恢复，不判定认知质量。"""

import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("practice_discussion", ROOT / "scripts/practice-discussion.py")
records = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(records)


class DiscussionRecordTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="practice-discussion-")
        self.root = Path(self.temporary.name)
        self.git("init", "--quiet")
        (self.root / ".gitignore").write_text("/.practice-state/\n", encoding="utf-8")
        self.topic = "public-account-writing"
        entry = self.root / "practice/topics" / self.topic / "README.md"
        entry.parent.mkdir(parents=True)
        entry.write_text("# 合成写作主题\n", encoding="utf-8")
        self.directory = self.root / ".practice-state" / self.topic / "review"

    def tearDown(self):
        self.temporary.cleanup()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def save(self, expected, body="# 合成讨论\n\n先讨论读者；尚无结论。\n"):
        return records.save_record(self.root, self.topic, "review", expected, body)

    def assert_error(self, code, call):
        with self.assertRaises(records.RecordError) as caught:
            call()
        self.assertEqual(caught.exception.code, code)

    def test_save_reopen_and_resume_history_without_modifying_topic(self):
        first = self.save("missing")
        second = self.save(first["revision"], "# 合成讨论\n\n读者变化，先比较条件；未确认个人风格。\n")
        current = records.read_record(self.root, self.topic, "review")
        self.assertEqual(current["revision"], second["revision"])
        self.assertEqual(current["previous_revision"], first["revision"])
        old = records.read_record(self.root, self.topic, "review", first["revision"])
        self.assertIn("尚无结论", old["body"])
        self.assertEqual((self.root / "practice/topics" / self.topic / "README.md").read_text(encoding="utf-8"), "# 合成写作主题\n")
        listed = records.list_records(self.root, self.topic)
        self.assertNotIn("body", listed["records"][0])
        self.assertEqual(listed["problems"], [])

    def test_stale_writer_cannot_overwrite_newer_decision(self):
        first = self.save("missing")
        second = self.save(first["revision"], "新决定：暂不形成长期认知。")
        self.assert_error("conflict", lambda: self.save(first["revision"], "旧会话的总结"))
        self.assertEqual(records.read_record(self.root, self.topic, "review")["revision"], second["revision"])
        self.assert_error("conflict", lambda: self.save("missing"))

    def test_duplicate_body_does_not_generate_extra_revision(self):
        first = self.save("missing")
        second = self.save(first["revision"])
        self.assertEqual(first["revision"], second["revision"])
        self.assertTrue(second["unchanged"])

    def test_interruption_before_replace_preserves_current_and_retry_recovers(self):
        first = self.save("missing")
        real_replace = os.replace

        def interrupted(source, target):
            if Path(target).name == "record.json":
                raise OSError("synthetic interruption")
            return real_replace(source, target)

        with mock.patch.object(records.os, "replace", side_effect=interrupted):
            with self.assertRaises(OSError):
                self.save(first["revision"], "第二阶段，保留开放问题。")
        self.assertEqual(records.read_record(self.root, self.topic, "review")["revision"], first["revision"])
        self.assertFalse((self.directory / ".lock").exists())
        self.assertEqual(list(self.directory.glob(".writing-*")), [])
        second = self.save(first["revision"], "第二阶段，保留开放问题。")
        self.assertNotEqual(second["revision"], first["revision"])

    def test_corrupt_current_does_not_silently_fall_back(self):
        first = self.save("missing")
        self.save(first["revision"], "后续更新")
        (self.directory / "record.json").write_text('{"broken":true}', encoding="utf-8")
        self.assert_error("invalid-record", lambda: records.read_record(self.root, self.topic, "review"))
        self.assert_error("invalid-record", lambda: self.save("missing"))
        recovered = records.read_record(self.root, self.topic, "review", first["revision"])
        self.assertIn("尚无结论", recovered["body"])
        self.assertEqual(records.list_records(self.root, self.topic)["problems"][0]["code"], "invalid-record")

    def test_two_concurrent_writers_preserve_one_complete_result(self):
        first = self.save("missing")

        def writer(number):
            try:
                return self.save(first["revision"], f"完整的合成决定 {number}")
            except records.RecordError as error:
                return {"error": error.code}

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(writer, [1, 2]))
        self.assertEqual(sum("saved" in r for r in results), 1)
        self.assertIn(next(r["error"] for r in results if "error" in r), ("locked", "conflict"))
        current = records.read_record(self.root, self.topic, "review")
        self.assertIn(current["body"], ("完整的合成决定 1", "完整的合成决定 2"))

    def test_ignored_path_and_no_tracked_material_required(self):
        (self.root / ".gitignore").write_text("", encoding="utf-8")
        self.assert_error("not-private-worktree", lambda: self.save("missing"))
        (self.root / ".gitignore").write_text("/.practice-state/\n", encoding="utf-8")
        self.directory.mkdir(parents=True)
        (self.directory / "private.txt").write_text("synthetic", encoding="utf-8")
        self.git("add", "-f", ".practice-state")
        self.assert_error("not-private-worktree", lambda: self.save("missing"))

    def test_paths_unknown_topics_and_locks_are_not_bypassed(self):
        self.assert_error("invalid-id", lambda: records.save_record(self.root, self.topic, "../outside", "missing", "x"))
        self.assert_error("unknown-topic", lambda: records.save_record(self.root, "invented-topic", "review", "missing", "x"))
        self.directory.mkdir(parents=True)
        (self.directory / ".lock").write_text("unverified old process", encoding="utf-8")
        self.assert_error("locked", lambda: self.save("missing"))
        self.assertTrue((self.directory / ".lock").exists())

    def test_specific_git_unignore_exception_prevents_writing(self):
        (self.root / ".gitignore").write_text(
            ".practice-state/*\n!.practice-state/public-account-writing/\n"
            ".practice-state/public-account-writing/*\n"
            "!.practice-state/public-account-writing/review/\n", encoding="utf-8",
        )
        self.assert_error("not-private-worktree", lambda: self.save("missing"))
        self.assertFalse((self.directory / "record.json").exists())

    def test_exact_archive_unignore_does_not_leak_old_body(self):
        first = self.save("missing")
        history = self.directory / "history"
        history.mkdir()
        old_name = first["revision"] + ".json"
        (self.root / ".gitignore").write_text(
            ".practice-state/*\n!.practice-state/public-account-writing/\n"
            ".practice-state/public-account-writing/*\n"
            "!.practice-state/public-account-writing/review/\n"
            ".practice-state/public-account-writing/review/*\n"
            "!.practice-state/public-account-writing/review/history/\n"
            ".practice-state/public-account-writing/review/history/*\n"
            f"!.practice-state/public-account-writing/review/history/{old_name}\n", encoding="utf-8",
        )
        self.assert_error("not-private-worktree", lambda: self.save(first["revision"], "新内容"))
        self.assertFalse((history / old_name).exists())
        self.assertEqual(records.read_record(self.root, self.topic, "review")["revision"], first["revision"])

    def test_directory_link_cannot_redirect_state(self):
        outside = self.root / "outside"
        outside.mkdir()
        try:
            (self.root / ".practice-state").symlink_to(outside, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            # Windows 普通用户可能不能建立符号链接，使用同样需要被拒绝的目录连接点。
            created = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(self.root / ".practice-state"), str(outside)],
                capture_output=True, check=False,
            )
            if created.returncode:
                self.skipTest("当前 Windows 无法建立用于边界测试的目录链接")
        self.assert_error("unsafe-path", lambda: self.save("missing"))
        self.assertEqual(list(outside.iterdir()), [])

    def test_oversized_body_and_tampering_are_rejected(self):
        self.assert_error("invalid-body", lambda: self.save("missing", "x" * (records.MAX_BODY_BYTES + 1)))
        first = self.save("missing")
        path = self.directory / "record.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["body"] = "changed without revision"
        path.write_text(json.dumps(value), encoding="utf-8")
        self.assert_error("invalid-record", lambda: records.read_record(self.root, self.topic, "review"))
        self.assert_error("invalid-record", lambda: self.save(first["revision"]))

    def test_cli_persists_and_reads_across_processes(self):
        source = self.root / "synthetic.md"
        source.write_text("# 合成材料\n\n下次继续比较两个读者。", encoding="utf-8")
        base = [os.sys.executable, str(ROOT / "scripts/practice-discussion.py"), "--repo", str(self.root)]
        args = ["--topic", self.topic, "--discussion", "review"]
        saved = subprocess.run([*base, "save", *args, "--expect", "missing", "--body-file", str(source)], capture_output=True, encoding="utf-8", check=True)
        read = subprocess.run([*base, "read", *args], capture_output=True, encoding="utf-8", check=True)
        self.assertEqual(json.loads(saved.stdout)["revision"], json.loads(read.stdout)["revision"])
        self.assertIn("两个读者", json.loads(read.stdout)["body"])


if __name__ == "__main__":
    unittest.main()
