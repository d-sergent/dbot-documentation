#!/opt/homebrew/bin/python3.11
"""Gestion native de l'alimentation macOS pour le pipeline RAG D-Bot.

Fournit :
1. Un garde anti-veille lie au PID exact (``/usr/bin/caffeinate -i -m -s -w <pid>``)
   qui empeche la mise en veille systeme et disque pendant les traitements tout
   en laissant l'ecran s'eteindre normalement.
2. Un declencheur de mise en veille forcee (``/usr/bin/pmset sleepnow``) sans
   privileges root ni AppleScript.
3. ``NightSleepController`` pour ``rag_monitor_ui.py`` : compte a rebours
   annulable (Mode Nuit), suivi des sous-processus et mise en veille en fin de
   traitement (y compris en cas d'echec si ``sleep_on_error=True``).
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

CAFFEINATE_BIN = "/usr/bin/caffeinate"
PMSET_BIN = "/usr/bin/pmset"
DEFAULT_SLEEP_GRACE_SECONDS = 45


def is_macos_power_supported(
    *,
    platform_name: str | None = None,
    caffeinate_bin: str = CAFFEINATE_BIN,
    pmset_bin: str = PMSET_BIN,
) -> bool:
    """Indique si ``caffeinate`` et ``pmset`` sont disponibles sur macOS."""
    plat = sys.platform if platform_name is None else platform_name
    if plat != "darwin":
        return False
    return Path(caffeinate_bin).is_file() and Path(pmset_bin).is_file()


def start_caffeinate_for_pid(
    pid: int | None = None,
    *,
    prevent_display: bool = False,
    popen_fn: Callable[..., Any] = subprocess.Popen,
    caffeinate_bin: str = CAFFEINATE_BIN,
) -> Any | None:
    """Demarre ``/usr/bin/caffeinate`` attache au PID cible (sans bloquer l'extinction ecran par defaut)."""
    target_pid = os.getpid() if pid is None else int(pid)
    if target_pid <= 0:
        return None
    if popen_fn is subprocess.Popen:
        if sys.platform != "darwin" or not Path(caffeinate_bin).is_file():
            return None

    cmd = [caffeinate_bin, "-i", "-m", "-s"]
    if prevent_display:
        cmd.append("-d")
    cmd.extend(["-w", str(target_pid)])

    try:
        return popen_fn(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        return None


def stop_caffeinate(proc: Any | None) -> None:
    """Arrete proprement et de maniere idempotente un processus ``caffeinate``."""
    if proc is None:
        return
    try:
        if proc.poll() is not None:
            return
    except OSError:
        return
    try:
        proc.terminate()
    except (ProcessLookupError, OSError):
        return
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
            proc.wait(timeout=2)
        except (ProcessLookupError, OSError, subprocess.TimeoutExpired):
            pass
    except OSError:
        pass


class CaffeinateGuard:
    """Gestionnaire de contexte empechant la mise en veille systeme macOS."""

    def __init__(
        self,
        *,
        pid: int | None = None,
        enabled: bool = True,
        prevent_display: bool = False,
        popen_fn: Callable[..., Any] = subprocess.Popen,
        caffeinate_bin: str = CAFFEINATE_BIN,
    ) -> None:
        self.pid = os.getpid() if pid is None else int(pid)
        self.enabled = bool(enabled)
        self.prevent_display = bool(prevent_display)
        self._popen_fn = popen_fn
        self._caffeinate_bin = caffeinate_bin
        self._proc: Any | None = None

    @property
    def active(self) -> bool:
        """Indique si le verrou ``caffeinate`` est actuellement actif."""
        if self._proc is None:
            return False
        try:
            return self._proc.poll() is None
        except OSError:
            return False

    def start(self) -> bool:
        """Demarre le sous-processus ``caffeinate`` si active."""
        if not self.enabled or self.active:
            return self.active
        self._proc = start_caffeinate_for_pid(
            self.pid,
            prevent_display=self.prevent_display,
            popen_fn=self._popen_fn,
            caffeinate_bin=self._caffeinate_bin,
        )
        return self.active

    def release(self) -> None:
        """Libere de maniere idempotente le verrou ``caffeinate``."""
        proc = self._proc
        self._proc = None
        stop_caffeinate(proc)

    def __enter__(self) -> CaffeinateGuard:
        self.start()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.release()


def trigger_system_sleep(
    *,
    dry_run: bool = False,
    run_fn: Callable[..., Any] = subprocess.run,
    pmset_bin: str = PMSET_BIN,
) -> tuple[bool, str]:
    """Declenche la mise en veille immediate de macOS via ``/usr/bin/pmset sleepnow``."""
    if dry_run:
        return True, "DRY-RUN: /usr/bin/pmset sleepnow simule."
    if run_fn is subprocess.run and not Path(pmset_bin).is_file():
        return False, f"{pmset_bin} introuvable."
    try:
        res = run_fn(
            [pmset_bin, "sleepnow"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"Echec pmset sleepnow : {exc}"

    if res.returncode == 0:
        return True, "Mise en veille systeme macOS declenchee (pmset sleepnow)."
    err_detail = (res.stderr or res.stdout or "").strip()
    return False, f"pmset sleepnow a retourne {res.returncode}{(': ' + err_detail) if err_detail else ''}."


class NightSleepController:
    """Controleur thread-safe d'anti-veille et de Mode Nuit pour ``rag_monitor_ui``."""

    def __init__(
        self,
        *,
        is_external_busy_fn: Callable[[], bool] | None = None,
        popen_fn: Callable[..., Any] = subprocess.Popen,
        sleep_fn: Callable[[], tuple[bool, str]] | None = None,
        now_fn: Callable[[], float] = time.monotonic,
        poll_interval_s: float = 1.0,
        default_grace_seconds: int = DEFAULT_SLEEP_GRACE_SECONDS,
        dry_run_sleep: bool = False,
        start_watcher: bool = True,
    ) -> None:
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._watcher_thread: threading.Thread | None = None

        self._is_external_busy_fn = is_external_busy_fn
        self._popen_fn = popen_fn
        self._dry_run_sleep = bool(dry_run_sleep)
        self._sleep_fn = sleep_fn or (lambda: trigger_system_sleep(dry_run=self._dry_run_sleep))
        self._now_fn = now_fn
        self._poll_interval_s = max(0.05, float(poll_interval_s))
        self._start_watcher = bool(start_watcher)

        self.sleep_after_armed: bool = False
        self.armed_saw_activity: bool = False
        self.sleep_on_error: bool = True
        self.grace_seconds: int = max(5, min(600, int(default_grace_seconds)))
        self.countdown_active: bool = False
        self.countdown_deadline: float | None = None
        self.tracked_jobs: dict[int, dict[str, Any]] = {}
        self._external_caffeinate: Any | None = None
        self.last_job_summary: dict[str, Any] | None = None
        self.last_event: str = "Alimentation standard (anti-veille auto active pendant les jobs)."
        self.sleep_triggered_count: int = 0

    def _is_external_busy_safe(self) -> bool:
        if self._is_external_busy_fn is None:
            return False
        try:
            return bool(self._is_external_busy_fn())
        except Exception:
            return False

    @staticmethod
    def _is_proc_alive(proc: Any | None) -> bool:
        if proc is None:
            return False
        try:
            return proc.poll() is None
        except OSError:
            return False

    def _any_caffeinate_active_locked(self) -> bool:
        if self._is_proc_alive(self._external_caffeinate):
            return True
        for job in self.tracked_jobs.values():
            if self._is_proc_alive(job.get("caffeinate_proc")):
                return True
        return False

    def _release_all_caffeinate_locked(self) -> None:
        stop_caffeinate(self._external_caffeinate)
        self._external_caffeinate = None
        for job in self.tracked_jobs.values():
            stop_caffeinate(job.get("caffeinate_proc"))
            job["caffeinate_proc"] = None

    def _ensure_watcher_locked(self) -> None:
        if not self._start_watcher or self._stop_event.is_set():
            return
        if self._watcher_thread is not None and self._watcher_thread.is_alive():
            return
        thread = threading.Thread(
            target=self._watcher_loop,
            name="dbot-night-sleep-watcher",
            daemon=True,
        )
        self._watcher_thread = thread
        thread.start()

    def _watcher_loop(self) -> None:
        while not self._stop_event.wait(self._poll_interval_s):
            with self._lock:
                self.tick()
                should_stay = bool(
                    self.tracked_jobs or self.sleep_after_armed or self.countdown_active
                )
                if not should_stay:
                    self._watcher_thread = None
                    return

    def register_job(
        self,
        proc: Any,
        label: str,
        *,
        keep_awake: bool = True,
        sleep_after: bool | None = None,
        grace_seconds: int | None = None,
    ) -> dict[str, Any]:
        """Enregistre un sous-processus lance depuis l'UI et active son anti-veille."""
        with self._lock:
            pid = int(getattr(proc, "pid", 0) or 0)
            caff_proc = None
            if keep_awake and pid > 0:
                caff_proc = start_caffeinate_for_pid(pid, popen_fn=self._popen_fn)

            self.tracked_jobs[pid] = {
                "proc": proc,
                "label": str(label or f"Job {pid}"),
                "started_at": self._now_fn(),
                "keep_awake": bool(keep_awake),
                "caffeinate_proc": caff_proc,
            }

            if grace_seconds is not None:
                self.grace_seconds = max(5, min(600, int(grace_seconds)))

            if sleep_after is True:
                self.sleep_after_armed = True
                self.armed_saw_activity = True
            elif self.sleep_after_armed:
                self.armed_saw_activity = True

            self.countdown_active = False
            self.countdown_deadline = None

            if self.sleep_after_armed:
                self.last_event = (
                    f"Job lance ({label}) avec anti-veille et Mode Nuit arme (veille auto a la fin)."
                )
            elif keep_awake:
                self.last_event = f"Job lance ({label}) avec anti-veille macOS active."
            else:
                self.last_event = f"Job lance ({label}) sans anti-veille."

            self._ensure_watcher_locked()
            return self.get_status()

    def set_night_mode(
        self,
        *,
        enabled: bool,
        grace_seconds: int | None = None,
        sleep_on_error: bool | None = None,
    ) -> dict[str, Any]:
        """Active ou desactive le Mode Nuit (veille forcee en fin de traitement)."""
        with self._lock:
            if grace_seconds is not None:
                self.grace_seconds = max(5, min(600, int(grace_seconds)))
            if sleep_on_error is not None:
                self.sleep_on_error = bool(sleep_on_error)

            if enabled:
                self.sleep_after_armed = True
                self.countdown_active = False
                self.countdown_deadline = None
                ext_busy = self._is_external_busy_safe()
                busy = bool(self.tracked_jobs) or ext_busy
                if busy:
                    self.armed_saw_activity = True
                    if ext_busy and not self._any_caffeinate_active_locked():
                        self._external_caffeinate = start_caffeinate_for_pid(
                            os.getpid(), popen_fn=self._popen_fn
                        )
                    self.last_event = (
                        "Mode Nuit arme sur job actif : anti-veille maintenu, mise en veille des la fin."
                    )
                else:
                    self.armed_saw_activity = False
                    self.last_event = (
                        "Mode Nuit arme : en attente d'un job Auto-Heal / Indexation / Hygiene."
                    )
                self._ensure_watcher_locked()
            else:
                self.sleep_after_armed = False
                self.armed_saw_activity = False
                self.countdown_active = False
                self.countdown_deadline = None
                stop_caffeinate(self._external_caffeinate)
                self._external_caffeinate = None
                self.last_event = "Mode Nuit desactive."

            return self.get_status()

    def cancel_sleep(self) -> dict[str, Any]:
        """Annule immediatement le compte a rebours et desarme le Mode Nuit."""
        with self._lock:
            self.countdown_active = False
            self.countdown_deadline = None
            self.sleep_after_armed = False
            self.armed_saw_activity = False
            stop_caffeinate(self._external_caffeinate)
            self._external_caffeinate = None
            self.last_event = "Mise en veille annulee par l'utilisateur."
            return self.get_status()

    def tick(self) -> dict[str, Any]:
        """Fait progresser la machine a etats (reap jobs, anti-veille, compte a rebours, sleepnow)."""
        with self._lock:
            now = self._now_fn()

            for pid in list(self.tracked_jobs.keys()):
                job = self.tracked_jobs[pid]
                proc = job.get("proc")
                try:
                    rc = proc.poll() if proc is not None else 0
                except OSError:
                    rc = -1
                if rc is None:
                    continue

                stop_caffeinate(job.get("caffeinate_proc"))
                job["caffeinate_proc"] = None
                self.last_job_summary = {
                    "pid": pid,
                    "label": job.get("label", f"Job {pid}"),
                    "returncode": int(rc),
                    "finished_at": datetime.now(timezone.utc).isoformat(),
                }
                self.tracked_jobs.pop(pid, None)

                if int(rc) != 0:
                    if self.sleep_after_armed and not self.sleep_on_error:
                        self.sleep_after_armed = False
                        self.armed_saw_activity = False
                        self.countdown_active = False
                        self.countdown_deadline = None
                        self.last_event = (
                            f"Job {self.last_job_summary['label']} termine en erreur (code {rc}) — "
                            "mise en veille annulee (sleep_on_error=False)."
                        )
                    elif self.sleep_after_armed:
                        self.last_event = (
                            f"Job {self.last_job_summary['label']} termine en erreur (code {rc}) — "
                            "Mode Nuit maintenu (mise en veille malgre echec)."
                        )

            ext_busy = self._is_external_busy_safe()
            busy = bool(self.tracked_jobs) or ext_busy

            if busy:
                if self.sleep_after_armed:
                    self.armed_saw_activity = True
                if self.countdown_active:
                    self.countdown_active = False
                    self.countdown_deadline = None
                    self.last_event = (
                        "Nouvelle activite detectee — compte a rebours veille mis en pause."
                    )
                if ext_busy and self.sleep_after_armed and not self._any_caffeinate_active_locked():
                    self._external_caffeinate = start_caffeinate_for_pid(
                        os.getpid(), popen_fn=self._popen_fn
                    )
                return self.get_status()

            if self._external_caffeinate is not None:
                stop_caffeinate(self._external_caffeinate)
                self._external_caffeinate = None

            if self.sleep_after_armed and self.armed_saw_activity:
                if not self.countdown_active:
                    self.countdown_active = True
                    self.countdown_deadline = now + self.grace_seconds
                    err_note = ""
                    if (
                        self.last_job_summary is not None
                        and int(self.last_job_summary.get("returncode", 0)) != 0
                    ):
                        err_note = f" (malgre echec code {self.last_job_summary['returncode']})"
                    self.last_event = (
                        f"Traitement termine{err_note} — mise en veille dans {self.grace_seconds} s."
                    )
                elif self.countdown_deadline is not None and now >= self.countdown_deadline:
                    # Double verification de securite avant pmset sleepnow
                    if self.tracked_jobs or self._is_external_busy_safe():
                        self.countdown_active = False
                        self.countdown_deadline = None
                        self.last_event = (
                            "Nouvelle activite detectee avant veille — compte a rebours annule."
                        )
                        return self.get_status()

                    self._release_all_caffeinate_locked()
                    self.countdown_active = False
                    self.countdown_deadline = None
                    self.sleep_after_armed = False
                    self.armed_saw_activity = False

                    ok, msg = self._sleep_fn()
                    if ok:
                        self.sleep_triggered_count += 1
                    self.last_event = msg

            return self.get_status()

    def get_status(self) -> dict[str, Any]:
        """Retourne l'etat JSON-serialisable courant du controleur."""
        with self._lock:
            now = self._now_fn()
            remaining = 0
            if self.countdown_active and self.countdown_deadline is not None:
                remaining = max(0, int(round(self.countdown_deadline - now)))

            jobs_list = [
                {
                    "pid": pid,
                    "label": str(job.get("label") or f"Job {pid}"),
                    "elapsed_s": max(0.0, round(now - float(job.get("started_at", now)), 1)),
                    "keep_awake": bool(job.get("keep_awake", True)),
                }
                for pid, job in self.tracked_jobs.items()
            ]

            return {
                "supported": is_macos_power_supported(),
                "keep_awake_active": self._any_caffeinate_active_locked(),
                "sleep_after_armed": self.sleep_after_armed,
                "armed_saw_activity": self.armed_saw_activity,
                "sleep_on_error": self.sleep_on_error,
                "grace_seconds": self.grace_seconds,
                "countdown_active": self.countdown_active,
                "countdown_remaining_s": remaining,
                "tracked_jobs": jobs_list,
                "last_job_summary": dict(self.last_job_summary) if self.last_job_summary else None,
                "last_event": self.last_event,
                "sleep_triggered_count": self.sleep_triggered_count,
            }

    def shutdown(self) -> None:
        """Arrete le thread de surveillance et libere tous les ``caffeinate``."""
        self._stop_event.set()
        with self._lock:
            self._release_all_caffeinate_locked()
