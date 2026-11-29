#!/opt/homebrew/bin/python3.11
"""Tests unitaires du pilotage d'alimentation macOS (caffeinate + Mode Nuit pmset sleepnow)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAG_DIR = Path(__file__).resolve().parent
if str(RAG_DIR) not in sys.path:
    sys.path.insert(0, str(RAG_DIR))

from fastapi.testclient import TestClient  # noqa: E402

import index_docs  # noqa: E402
import rag_monitor_ui  # noqa: E402
from rag_power import (  # noqa: E402
    CAFFEINATE_BIN,
    CaffeinateGuard,
    NightSleepController,
)


class _FakeClock:
    def __init__(self, initial: float = 100.0) -> None:
        self.t = float(initial)

    def now(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += float(seconds)


class _FakeProcess:
    def __init__(self, pid: int = 4242, rc: int | None = None) -> None:
        self.pid = pid
        self._rc = rc
        self.terminated = False
        self.killed = False
        self.wait_calls = 0

    def poll(self) -> int | None:
        return self._rc

    def terminate(self) -> None:
        self.terminated = True
        if self._rc is None:
            self._rc = -15

    def kill(self) -> None:
        self.killed = True
        self._rc = -9

    def wait(self, timeout: float | None = None) -> int:
        self.wait_calls += 1
        if self._rc is None:
            self._rc = 0
        return self._rc


class TestRagPower(unittest.TestCase):
    def test_caffeinate_guard_args_and_release(self) -> None:
        calls: list[tuple[list[str], dict]] = []
        created_procs: list[_FakeProcess] = []

        def fake_popen(cmd, **kwargs):
            calls.append((list(cmd), dict(kwargs)))
            proc = _FakeProcess(pid=7000 + len(calls))
            created_procs.append(proc)
            return proc

        guard = CaffeinateGuard(pid=12345, enabled=True, popen_fn=fake_popen)
        with guard:
            self.assertTrue(guard.active)
            self.assertEqual(len(calls), 1)
            cmd, kwargs = calls[0]
            self.assertEqual(cmd, [CAFFEINATE_BIN, "-i", "-m", "-s", "-w", "12345"])
            self.assertNotIn("-d", cmd)
            self.assertFalse(kwargs.get("shell", False))

        self.assertFalse(guard.active)
        self.assertTrue(created_procs[0].terminated)
        guard.release()  # idempotent

    def test_night_controller_lifecycle_and_sleep_on_failure(self) -> None:
        clock = _FakeClock(1000.0)
        caff_procs: list[_FakeProcess] = []
        sleep_calls: list[str] = []
        ext_busy = False

        def fake_popen(cmd, **kwargs):
            proc = _FakeProcess(pid=8000 + len(caff_procs))
            caff_procs.append(proc)
            return proc

        def fake_sleep() -> tuple[bool, str]:
            sleep_calls.append("sleepnow")
            return True, "Veille simulee OK"

        ctrl = NightSleepController(
            is_external_busy_fn=lambda: ext_busy,
            popen_fn=fake_popen,
            sleep_fn=fake_sleep,
            now_fn=clock.now,
            default_grace_seconds=45,
            start_watcher=False,
        )

        # 1. Mode Nuit arme avant le job -> ne declenche pas de veille a vide
        st = ctrl.set_night_mode(enabled=True, grace_seconds=45, sleep_on_error=True)
        self.assertTrue(st["sleep_after_armed"])
        self.assertFalse(st["armed_saw_activity"])
        st = ctrl.tick()
        self.assertFalse(st["countdown_active"])
        self.assertEqual(sleep_calls, [])

        # 2. Lancement d'un job -> caffeinate actif + armed_saw_activity=True
        job = _FakeProcess(pid=5555, rc=None)
        st = ctrl.register_job(job, label="Auto-Heal test", keep_awake=True)
        self.assertTrue(st["keep_awake_active"])
        self.assertTrue(st["armed_saw_activity"])
        self.assertEqual(len(caff_procs), 1)

        # 3. Fin du job EN ECHEC (rc=1) -> compte a rebours declenche malgre l'echec
        job._rc = 1
        st = ctrl.tick()
        self.assertFalse(st["keep_awake_active"])
        self.assertTrue(st["countdown_active"])
        self.assertEqual(st["countdown_remaining_s"], 45)
        self.assertEqual(st["last_job_summary"]["returncode"], 1)
        self.assertEqual(sleep_calls, [])

        # 4. Echeance atteinte -> veille declenchee une fois et Mode Nuit desarme
        clock.advance(46.0)
        st = ctrl.tick()
        self.assertEqual(len(sleep_calls), 1)
        self.assertEqual(st["sleep_triggered_count"], 1)
        self.assertFalse(st["sleep_after_armed"])
        self.assertFalse(st["countdown_active"])

        # 5. Au reveil suivant, tick() ne re-declenche pas sleep
        clock.advance(120.0)
        st = ctrl.tick()
        self.assertEqual(len(sleep_calls), 1)

    def test_night_controller_cancel_and_pause_on_external_lock(self) -> None:
        clock = _FakeClock(500.0)
        sleep_calls: list[str] = []
        ext_busy = False

        ctrl = NightSleepController(
            is_external_busy_fn=lambda: ext_busy,
            popen_fn=lambda cmd, **kw: _FakeProcess(pid=9001),
            sleep_fn=lambda: (sleep_calls.append("sleep") or (True, "ok")),
            now_fn=clock.now,
            default_grace_seconds=30,
            start_watcher=False,
        )
        ctrl.set_night_mode(enabled=True, grace_seconds=30, sleep_on_error=True)
        job = _FakeProcess(pid=5001, rc=None)
        ctrl.register_job(job, label="Hygiene")
        job._rc = 0
        st = ctrl.tick()
        self.assertTrue(st["countdown_active"])

        # Une activite externe apparait pendant le compte a rebours -> pause
        ext_busy = True
        st = ctrl.tick()
        self.assertFalse(st["countdown_active"])
        self.assertEqual(sleep_calls, [])

        # Activite terminee -> nouveau compte a rebours, puis annulation manuelle
        ext_busy = False
        st = ctrl.tick()
        self.assertTrue(st["countdown_active"])
        st = ctrl.cancel_sleep()
        self.assertFalse(st["countdown_active"])
        self.assertFalse(st["sleep_after_armed"])
        clock.advance(60.0)
        ctrl.tick()
        self.assertEqual(sleep_calls, [])

    def test_index_docs_cli_power_control_and_sleep_on_error(self) -> None:
        args_default = index_docs.parse_cli_args(["--update"])
        self.assertFalse(args_default.no_keep_awake)
        self.assertFalse(args_default.sleep_after)
        self.assertFalse(args_default.no_sleep_on_error)

        args_night = index_docs.parse_cli_args(
            ["--update", "--sleep-after", "--sleep-grace-seconds", "15"]
        )
        self.assertTrue(args_night.sleep_after)
        self.assertEqual(args_night.sleep_grace_seconds, 15)

        events: list[str] = []

        class _MockGuard:
            def __init__(self, *, enabled: bool = True, **kw) -> None:
                self.enabled = enabled
                self._active = False

            @property
            def active(self) -> bool:
                return self._active

            def start(self) -> bool:
                if self.enabled:
                    self._active = True
                    events.append("guard_start")
                return self._active

            def release(self) -> None:
                if self._active:
                    self._active = False
                    events.append("guard_release")

        async def _fast_sleep(_sec: float) -> None:
            events.append("grace_tick")

        async def _failing_run(_args) -> None:
            events.append("run_fail")
            raise RuntimeError("Erreur LLM simulee")

        def _fake_sleep_fn() -> tuple[bool, str]:
            events.append("sleep_called")
            return True, "Veille forcee OK"

        import asyncio

        # 1. Par defaut : en cas d'erreur, garde libere PUIS veille declenchee
        args_err = index_docs.parse_cli_args(
            ["--update", "--sleep-after", "--sleep-grace-seconds", "2"]
        )
        with self.assertRaises(RuntimeError):
            asyncio.run(
                index_docs.run_cli_with_power_control(
                    args_err,
                    run_fn=_failing_run,
                    caffeinate_cls=_MockGuard,
                    sleep_fn=_fake_sleep_fn,
                    is_lock_active_fn=lambda _p: False,
                    sleep_coro=_fast_sleep,
                )
            )
        self.assertEqual(
            events,
            ["guard_start", "run_fail", "guard_release", "grace_tick", "grace_tick", "sleep_called"],
        )

        # 2. --no-sleep-on-error annule la veille en cas d'exception
        events.clear()
        args_no_err_sleep = index_docs.parse_cli_args(
            ["--update", "--sleep-after", "--no-sleep-on-error", "--sleep-grace-seconds", "1"]
        )
        with self.assertRaises(RuntimeError):
            asyncio.run(
                index_docs.run_cli_with_power_control(
                    args_no_err_sleep,
                    run_fn=_failing_run,
                    caffeinate_cls=_MockGuard,
                    sleep_fn=_fake_sleep_fn,
                    is_lock_active_fn=lambda _p: False,
                    sleep_coro=_fast_sleep,
                )
            )
        self.assertNotIn("sleep_called", events)

        # 3. Verrou externe actif -> pas de mise en veille
        events.clear()

        async def _ok_run(_args) -> None:
            events.append("run_ok")

        res = asyncio.run(
            index_docs.run_cli_with_power_control(
                index_docs.parse_cli_args(["--update", "--sleep-after", "--sleep-grace-seconds", "1"]),
                run_fn=_ok_run,
                caffeinate_cls=_MockGuard,
                sleep_fn=_fake_sleep_fn,
                is_lock_active_fn=lambda _p: True,
                sleep_coro=_fast_sleep,
            )
        )
        self.assertFalse(res["sleep_triggered"])
        self.assertNotIn("sleep_called", events)

        # 4. KeyboardInterrupt -> annule la veille
        events.clear()

        async def _kb_run(_args) -> None:
            raise KeyboardInterrupt()

        with self.assertRaises(KeyboardInterrupt):
            asyncio.run(
                index_docs.run_cli_with_power_control(
                    index_docs.parse_cli_args(["--update", "--sleep-after", "--sleep-grace-seconds", "1"]),
                    run_fn=_kb_run,
                    caffeinate_cls=_MockGuard,
                    sleep_fn=_fake_sleep_fn,
                    is_lock_active_fn=lambda _p: False,
                    sleep_coro=_fast_sleep,
                )
            )
        self.assertIn("guard_release", events)
        self.assertNotIn("sleep_called", events)

    def test_monitor_ui_power_endpoints_and_noop_auto_heal(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            db = tmp / "db"
            docs = tmp / "docs"
            log = tmp / "rag_indexing.log"
            db.mkdir()
            docs.mkdir()

            sleep_calls: list[str] = []
            ctrl = NightSleepController(
                is_external_busy_fn=lambda: False,
                popen_fn=lambda cmd, **kw: _FakeProcess(pid=9901),
                sleep_fn=lambda: (sleep_calls.append("sleep") or (True, "ok")),
                start_watcher=False,
            )

            with (
                patch("rag_monitor_ui.detect_live_indexing_status", return_value={"indexing_active": False}),
                patch("rag_monitor_ui.is_indexing_lock_active", return_value=False),
                patch(
                    "rag_monitor_ui._AuditCache.get_report",
                    return_value={"documents": [], "summary": {"orphans_count": 0}, "cad_drift": {}},
                ),
            ):
                app = rag_monitor_ui.create_app(
                    db_path=db,
                    docs_root=docs,
                    log_path=log,
                    power_controller=ctrl,
                )
                client = TestClient(app)

                home = client.get("/")
                self.assertEqual(home.status_code, 200)
                self.assertIn("btn-night-mode", home.text)
                self.assertIn("power-pill", home.text)
                self.assertIn("night-sleep-banner", home.text)

                st_resp = client.get("/api/status")
                self.assertEqual(st_resp.status_code, 200)
                self.assertIn("power", st_resp.json())

                arm_resp = client.post(
                    "/api/power/night-mode",
                    json={"enabled": True, "grace_seconds": 30, "sleep_on_error": True},
                )
                self.assertEqual(arm_resp.status_code, 200)
                self.assertTrue(arm_resp.json()["sleep_after_armed"])
                self.assertFalse(arm_resp.json()["countdown_active"])

                # Auto-Heal noop ne doit JAMAIS activer armed_saw_activity ni declencher de veille
                noop_resp = client.post("/api/actions/auto-heal", json={"mode": "incremental"})
                self.assertEqual(noop_resp.status_code, 200)
                self.assertEqual(noop_resp.json()["status"], "noop")

                pw_resp = client.get("/api/power/status")
                self.assertEqual(pw_resp.status_code, 200)
                self.assertFalse(pw_resp.json()["armed_saw_activity"])
                self.assertFalse(pw_resp.json()["countdown_active"])
                self.assertEqual(sleep_calls, [])

                cancel_resp = client.post("/api/power/cancel-sleep")
                self.assertEqual(cancel_resp.status_code, 200)
                self.assertFalse(cancel_resp.json()["sleep_after_armed"])


if __name__ == "__main__":
    unittest.main()
