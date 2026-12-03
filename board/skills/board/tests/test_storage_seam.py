# -*- coding: utf-8 -*-
"""R9 看板存储 seam：db 拥有 SQL/history，collect/render 不碰，writer 单提交点。

删除测试：任一 seam 退化（collect 拼 SQL、collect/render 直接 commit/写
history、refresh 提前提交），对应断言变红；产物写失败导致消费者选中新
run，是本文件最关键的回归。
"""
import inspect
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(HERE)
SCRIPTS_DIR = os.path.join(SKILL_ROOT, "scripts")
SCHEMA_DIR = os.path.join(SKILL_ROOT, "schema")
for p in (SKILL_ROOT, SCRIPTS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from _tmpdir import mktmp  # noqa: E402
from boarddata import collect, config, db, render  # noqa: E402
import refresh  # noqa: E402  (scripts/refresh.py：writer 单提交点)


def _cfg():
    return {"name": "t", "repo": "o/r", "output": {"root": "boards"},
            "sources": [{"id": "x", "type": "no-such-type"}],
            "stages": [{"key": "queued", "label": "排队"}],
            "stage_rules": [{"when": "else", "stage": "queued"}]}


def _write_config(repo_root, cfg):
    path = os.path.join(repo_root, "board.config.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False)
    return path


class TestStorageSeamStatic(unittest.TestCase):
    """静态 seam：SQL 与提交点不许外泄。"""

    def test_collect_issues_no_raw_sql(self):
        src = inspect.getsource(collect)
        self.assertNotIn("conn.execute", src)  # 存储细节归 db.prune_* 所有
        self.assertNotIn("db.commit(", src)    # 提交点归 refresh writer

    def test_render_writes_no_history(self):
        src = inspect.getsource(render)
        self.assertNotIn("conn.execute", src)
        self.assertNotIn("db.commit(", src)
        # history 落盘只能走 db：render 里不许出现写模式 open
        for i, line in enumerate(src.splitlines()):
            s = line.strip()
            if s.startswith("#"):
                continue
            if 'open(' in s and '"w"' in s:
                self.fail(f"render.py:{i + 1} 直接写文件：{s}")
        self.assertEqual(render.HISTORY_FILENAME, db.HISTORY_FILENAME)
        self.assertEqual(render.TREND_KEEP, db.TREND_KEEP)


class TestCollectLeavesTransactionOpen(unittest.TestCase):
    """collect 只写事务缓冲：返回时数据 pending，提交是 writer 的事。"""

    def test_run_sources_does_not_commit(self):
        d = mktmp("seam-")
        conn = db.connect(db.db_path(d))
        try:
            db.migrate(conn, SCHEMA_DIR)
            db.commit(conn)
            report = collect.run_sources(
                _cfg(), {"repo_root": d, "paths": {}, "repo": "o/r",
                         "config": _cfg(), "no_network": True},
                conn, "r-new")
            self.assertIn("x", report["sources"])  # 未知源记 fail，不抛异常
            self.assertTrue(conn.in_transaction, "collect 内不许 commit")
        finally:
            conn.rollback()
            conn.close()


class TestHistoryStore(unittest.TestCase):
    def test_append_is_idempotent_per_run(self):
        d = mktmp("seam-hist-")
        kpi = render.compute_kpi([])
        self.assertTrue(db.append_history(d, "r1", kpi, {}))
        db.append_history(d, "r1", kpi, {})
        rows = db.read_trend(d)
        self.assertEqual([r["run_id"] for r in rows], ["r1"])

    def test_build_row_matches_persisted_shape(self):
        kpi = render.compute_kpi([])
        row = db.build_history_row("rx", kpi, {"s": {"status": "fail"}})
        self.assertEqual(row["run_id"], "rx")
        self.assertEqual(row["degraded"], ["s"])
        self.assertNotIn("by_stage", row["kpi"])


class TestWriterSingleCommit(unittest.TestCase):
    """writer 单提交点：产物（board.json/index.html）有一件写失败，
    DB 回滚 + history 不追写，latest_run 仍指旧 run。"""

    def _seed_old_run(self, bdir):
        conn = db.connect(db.db_path(bdir))
        db.migrate(conn, SCHEMA_DIR)
        db.record_source(conn, "20200101T000000Z", "x", "no-such-type",
                         "fail", 0, "old")
        db.record_board_run(conn, "20200101T000000Z",
                            render.compute_kpi([]), {}, "old-bj", "old-html")
        db.commit(conn)
        conn.close()
        for name, body in (("board.json", '{"old": true}'),
                           ("index.html", "<html>old</html>")):
            with open(os.path.join(bdir, name), "w", encoding="utf-8") as f:
                f.write(body)

    def test_failed_artifact_write_keeps_old_run(self):
        repo = mktmp("seam-w-")
        cfg_path = _write_config(repo, _cfg())
        bdir = os.path.join(repo, "boards", "t")
        os.makedirs(bdir, exist_ok=True)
        self._seed_old_run(bdir)
        real_write = render.write_outputs

        def boom(*a, **k):
            raise OSError("disk full (injected)")

        render.write_outputs = boom
        try:
            res = refresh.run_refresh(repo, cfg_path, no_network=True)
        finally:
            render.write_outputs = real_write
        self.assertFalse(res["ok"])
        self.assertEqual(res["rc"], 3)
        conn = db.connect(db.db_path(bdir))
        try:
            self.assertEqual(db.latest_run(conn), "20200101T000000Z")
        finally:
            conn.close()
        with open(os.path.join(bdir, "board.json"), encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"old": true}')  # 旧快照原样保留
        self.assertFalse(os.path.exists(os.path.join(bdir, "history.jsonl")))

    def test_success_publishes_new_run_atomically(self):
        repo = mktmp("seam-w-ok-")
        cfg_path = _write_config(repo, _cfg())
        res = refresh.run_refresh(repo, cfg_path, no_network=True)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["rc"], 0)
        bdir = os.path.join(repo, "boards", "t")
        conn = db.connect(db.db_path(bdir))
        try:
            run = db.latest_run(conn)
            self.assertTrue(run and run != "20200101T000000Z")
        finally:
            conn.close()
        rows = db.read_trend(bdir)
        self.assertTrue(rows and rows[-1]["run_id"] == run)  # history 与产物同轮
        with open(os.path.join(bdir, "board.json"), encoding="utf-8") as f:
            bj = json.load(f)
        self.assertEqual(bj["run_id"], run)


if __name__ == "__main__":
    unittest.main()
