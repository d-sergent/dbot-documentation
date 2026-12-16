#!/opt/homebrew/bin/python3.11
"""Migration hors-ligne sans LLM des stores vectoriels NanoVectorDB vers le modele d'embedding actif.

Re-encode ``vdb_chunks.json``, ``vdb_entities.json`` et ``vdb_relationships.json``
depuis leurs textes deja extraits (0 appel LLM, 0 re-extraction GraphML), avec :
- Verrou ``IndexingFileLock`` et sauvegarde pre-migration.
- Reprise sur checkpoint (``--checkpoint-dir``) par tranches de 250 vecteurs.
- Remplacement atomique des 3 VDB uniquement une fois tous les vecteurs calcules.
- Anti-veille macOS (``CaffeinateGuard``) pendant le traitement et mise en veille
  optionnelle en fin de run (``--sleep-after`` via ``trigger_system_sleep``).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import sys
import time
import zlib
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import numpy as np
from nano_vectordb import NanoVectorDB
from nano_vectordb.dbs import buffer_string_to_array, f_VECTOR

_RAG_DIR = os.path.dirname(os.path.abspath(__file__))
if _RAG_DIR not in sys.path:
    sys.path.insert(0, _RAG_DIR)

from agent_indexing import IndexingFileLock, is_indexing_lock_active  # noqa: E402
from rag_power import CaffeinateGuard, trigger_system_sleep  # noqa: E402
from rag_runtime import (  # noqa: E402
    DEFAULT_EMBED_BATCH_SIZE,
    DEFAULT_FASTEMBED_CACHE_DIR,
    DEFAULT_ONNX_THREADS,
    build_embed_model,
    embed_texts_chunked,
    release_python_memory,
    resolve_default_db_path,
    resolve_embed_model,
)
from repair_db_sync import sync_db_to_backup_mirror  # noqa: E402

DEFAULT_CKPT_DIR = "/Users/Shared/dbot_rag_local/embed_migration_ckpt"
DEFAULT_LOG_FILE = os.path.join(_RAG_DIR, "embed_migration.log")
VDB_FILES = ("vdb_chunks.json", "vdb_entities.json", "vdb_relationships.json")
DEFAULT_EMBEDDING_DIM = 1024
DEFAULT_SAVE_EVERY = 250


def _log(msg: str, log_path: Path | None = None) -> None:
    line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    if log_path is not None:
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass


def _compute_ids_digest(ids: list[str], model_name: str) -> str:
    h = hashlib.sha256()
    h.update(model_name.encode("utf-8"))
    for item_id in ids:
        h.update(b"\n")
        h.update(item_id.encode("utf-8"))
    return h.hexdigest()


def _load_vdb_rows(vdb_path: Path) -> list[dict[str, Any]]:
    raw = json.loads(vdb_path.read_text(encoding="utf-8"))
    data = raw.get("data", [])
    if not isinstance(data, list):
        raise ValueError(f"Format inattendu dans {vdb_path}: 'data' doit etre une liste.")
    return data


def _reembed_store_to_checkpoint(
    *,
    vdb_name: str,
    rows: list[dict[str, Any]],
    embed_model: Any,
    model_name: str,
    batch_size: int,
    ckpt_dir: Path,
    save_every: int = DEFAULT_SAVE_EVERY,
    embedding_dim: int = DEFAULT_EMBEDDING_DIM,
    log_path: Path | None = None,
) -> np.ndarray:
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(vdb_name).stem
    npy_path = ckpt_dir / f"{stem}.npy"
    meta_path = ckpt_dir / f"{stem}.meta.json"

    ids = [str(r.get("__id__", "")) for r in rows]
    texts = [str(r.get("content", "")) for r in rows]
    digest = _compute_ids_digest(ids, model_name)
    total = len(rows)

    if total == 0:
        return np.zeros((0, embedding_dim), dtype=np.float32)

    done = 0
    vecs: np.ndarray | None = None
    if npy_path.is_file() and meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("digest") == digest and int(meta.get("total", -1)) == total:
                loaded = np.load(npy_path)
                done = min(int(meta.get("done", 0)), total)
                if loaded.shape == (total, embedding_dim) and done > 0:
                    vecs = loaded.astype(np.float32, copy=True)
                    _log(f"♻️ Reprise checkpoint {vdb_name} : {done}/{total} vecteurs deja calcules.", log_path)
        except Exception:
            done = 0
            vecs = None

    if vecs is None:
        vecs = np.zeros((total, embedding_dim), dtype=np.float32)
        done = 0

    t_start = time.perf_counter()
    step = max(1, int(save_every))
    for start in range(done, total, step):
        end = min(total, start + step)
        batch_vecs = embed_texts_chunked(
            embed_model,
            texts[start:end],
            batch_size=batch_size,
            context="document",
            model_name=model_name,
        )
        if batch_vecs.shape != (end - start, embedding_dim):
            raise ValueError(
                f"Dimension embedding invalide pour {vdb_name}: "
                f"attendu {(end - start, embedding_dim)}, recu {batch_vecs.shape}"
            )
        vecs[start:end] = batch_vecs
        np.save(npy_path, vecs)
        meta_path.write_text(
            json.dumps({"digest": digest, "total": total, "done": end, "model": model_name}),
            encoding="utf-8",
        )
        elapsed = max(0.001, time.perf_counter() - t_start)
        computed = end - done
        rate = computed / elapsed
        eta_min = ((total - end) / rate / 60.0) if rate > 0 else 0.0
        _log(
            f"  [{vdb_name}] {end}/{total} ({end * 100.0 / total:.1f} %) | "
            f"{rate:.2f} vec/s | ETA={eta_min:.1f} min",
            log_path,
        )

    return vecs


def encode_nanovdb_compressed_vector(vec: np.ndarray) -> str:
    """Encode un vecteur en Float16 + zlib + Base64 attendu par LightRAG NanoVectorDBStorage."""
    compressed = zlib.compress(vec.astype(np.float16).tobytes())
    return base64.b64encode(compressed).decode("utf-8")


def _write_nanovdb_atomic(
    vdb_path: Path,
    rows: list[dict[str, Any]],
    vecs: np.ndarray,
    embedding_dim: int = DEFAULT_EMBEDDING_DIM,
) -> None:
    tmp_path = vdb_path.with_name(f".{vdb_path.name}.tmp")
    if tmp_path.exists():
        tmp_path.unlink()

    nvd = NanoVectorDB(embedding_dim=embedding_dim, metric="cosine", storage_file=str(tmp_path))
    if rows:
        payload: list[dict[str, Any]] = []
        for row, vec in zip(rows, vecs):
            clean_row = {k: v for k, v in row.items() if k not in ("vector", f_VECTOR)}
            vec_f32 = vec.astype(np.float32, copy=False)
            clean_row["vector"] = encode_nanovdb_compressed_vector(vec_f32)
            clean_row[f_VECTOR] = vec_f32
            payload.append(clean_row)
        nvd.upsert(payload)
    nvd.save()
    os.replace(tmp_path, vdb_path)


def repair_compressed_vectors(
    *,
    db_path: Path,
    embedding_dim: int = DEFAULT_EMBEDDING_DIM,
    sync_mirror: bool = False,
    log_path: Path | None = Path(DEFAULT_LOG_FILE),
) -> dict[str, int]:
    """Regenere les champs par ligne ``vector`` manquants depuis ``matrix`` sans recalcul ONNX."""
    repaired: dict[str, int] = {}
    with IndexingFileLock(db_path):
        for fn in VDB_FILES:
            vdb_file = db_path / fn
            if not vdb_file.is_file():
                continue
            raw_obj = json.loads(vdb_file.read_text(encoding="utf-8"))
            rows = raw_obj.get("data", []) if isinstance(raw_obj, dict) else []
            mat_b64 = raw_obj.get("matrix") if isinstance(raw_obj, dict) else None
            dim = int(raw_obj.get("embedding_dim", embedding_dim)) if isinstance(raw_obj, dict) else embedding_dim
            if not rows or not mat_b64:
                repaired[fn] = 0
                continue
            mat = buffer_string_to_array(mat_b64).reshape(-1, dim)
            if len(mat) != len(rows):
                raise ValueError(f"Incoherence matrix/data dans {fn} : {len(mat)} != {len(rows)}")
            fixed_count = 0
            for idx, row in enumerate(rows):
                if isinstance(row, dict) and not row.get("vector"):
                    row["vector"] = encode_nanovdb_compressed_vector(mat[idx])
                    fixed_count += 1
            if fixed_count > 0:
                tmp_path = vdb_file.with_name(f".{vdb_file.name}.tmp")
                if tmp_path.exists():
                    tmp_path.unlink()
                tmp_path.write_text(json.dumps(raw_obj, ensure_ascii=False), encoding="utf-8")
                os.replace(tmp_path, vdb_file)
            repaired[fn] = fixed_count
            _log(f"🩹 Champs vector compresses restaures pour {fn} : {fixed_count}/{len(rows)}", log_path)
        if sync_mirror and any(repaired.values()):
            ok_m, msg_m = sync_db_to_backup_mirror(db_path)
            _log(f"💾 Miroir sauvegarde : {msg_m}" if ok_m else f"⚠️ Miroir sauvegarde : {msg_m}", log_path)
    return repaired


def _create_vdb_backup(db_path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = db_path.parent / f"{db_path.name}_backup_pre_embed_{stamp}"
    backup_dir.mkdir(parents=True, exist_ok=True)
    for fn in VDB_FILES:
        src = db_path / fn
        if src.is_file():
            shutil.copy2(src, backup_dir / fn)
    return backup_dir


def run_embedding_migration(
    *,
    db_path: Path,
    cache_dir: str | Path = DEFAULT_FASTEMBED_CACHE_DIR,
    model_name: str | None = None,
    threads: int = DEFAULT_ONNX_THREADS,
    batch_size: int = DEFAULT_EMBED_BATCH_SIZE,
    ckpt_dir: Path = Path(DEFAULT_CKPT_DIR),
    apply: bool = False,
    make_backup: bool = True,
    sync_mirror: bool = False,
    save_every: int = DEFAULT_SAVE_EVERY,
    embedding_dim: int = DEFAULT_EMBEDDING_DIM,
    log_path: Path | None = Path(DEFAULT_LOG_FILE),
) -> dict[str, Any]:
    """Execute (ou simule en --dry-run) la migration vectorielle des 3 stores LightRAG."""
    target_model = resolve_embed_model(model_name)
    stores_rows: dict[str, list[dict[str, Any]]] = {}
    counts: dict[str, int] = {}
    for fn in VDB_FILES:
        vdb_file = db_path / fn
        if not vdb_file.is_file():
            raise FileNotFoundError(f"Store manquant : {vdb_file}")
        rows = _load_vdb_rows(vdb_file)
        stores_rows[fn] = rows
        counts[fn] = len(rows)

    summary: dict[str, Any] = {
        "db_path": str(db_path),
        "target_model": target_model,
        "threads": int(threads),
        "batch_size": int(batch_size),
        "counts": counts,
        "applied": bool(apply),
        "backup_dir": None,
        "mirror_synced": False,
    }

    if not apply:
        _log(f"ℹ️ [DRY-RUN] Modele cible={target_model} | Volumes={counts}", log_path)
        return summary

    t_all = time.perf_counter()
    with IndexingFileLock(db_path):
        _log(f"🚀 Demarrage migration embedding -> {target_model} (threads={threads}, batch={batch_size})", log_path)
        embed_model = build_embed_model(cache_dir=cache_dir, model_name=target_model, threads=threads)
        computed_vecs: dict[str, np.ndarray] = {}
        try:
            for fn in VDB_FILES:
                _log(f"📐 Re-encodage de {fn} ({counts[fn]} vecteurs)...", log_path)
                computed_vecs[fn] = _reembed_store_to_checkpoint(
                    vdb_name=fn,
                    rows=stores_rows[fn],
                    embed_model=embed_model,
                    model_name=target_model,
                    batch_size=batch_size,
                    ckpt_dir=ckpt_dir,
                    save_every=save_every,
                    embedding_dim=embedding_dim,
                    log_path=log_path,
                )
        finally:
            del embed_model
            release_python_memory()

        if make_backup:
            bdir = _create_vdb_backup(db_path)
            summary["backup_dir"] = str(bdir)
            _log(f"💾 Sauvegarde VDB creee : {bdir}", log_path)

        for fn in VDB_FILES:
            _write_nanovdb_atomic(
                db_path / fn,
                stores_rows[fn],
                computed_vecs[fn],
                embedding_dim=embedding_dim,
            )
            _log(f"✅ Store mis a jour atomiquement : {fn} ({counts[fn]} vecteurs)", log_path)

        if sync_mirror:
            ok_m, msg_m = sync_db_to_backup_mirror(db_path)
            summary["mirror_synced"] = bool(ok_m)
            _log(f"🪞 Miroir sauvegarde : {msg_m}", log_path)
            if not ok_m:
                raise RuntimeError(f"Echec synchronisation miroir : {msg_m}")

    summary["elapsed_s"] = round(time.perf_counter() - t_all, 2)
    _log(f"🎉 Migration embedding terminee en {summary['elapsed_s']} s.", log_path)
    return summary


def main(
    argv: list[str] | None = None,
    *,
    sleep_fn: Callable[[], tuple[bool, str]] = trigger_system_sleep,
    sleep_delay_fn: Callable[[float], None] = time.sleep,
) -> int:
    parser = argparse.ArgumentParser(description="Migre les 3 VDB LightRAG vers le nouvel embedding sans LLM.")
    parser.add_argument("--db-path", default=resolve_default_db_path(), help="Chemin de la base LightRAG")
    parser.add_argument("--cache-dir", default=DEFAULT_FASTEMBED_CACHE_DIR, help="Dossier cache FastEmbed")
    parser.add_argument("--model", default=None, help="Modele cible (defaut: DEFAULT_EMBED_MODEL)")
    parser.add_argument("--threads", type=int, default=DEFAULT_ONNX_THREADS, help="Threads ONNX CPU (defaut: 8)")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_EMBED_BATCH_SIZE, help="Taille micro-lot (defaut: 1)")
    parser.add_argument("--checkpoint-dir", default=DEFAULT_CKPT_DIR, help="Dossier checkpoints de reprise")
    parser.add_argument("--apply", action="store_true", help="Applique la re-indexation vectorielle (sinon dry-run)")
    parser.add_argument(
        "--repair-compressed-vectors",
        action="store_true",
        help="Regenere uniquement les champs 'vector' compresses manquants depuis 'matrix' (0 recalcul ONNX)",
    )
    parser.add_argument("--no-backup", action="store_true", help="Desactive la copie pre-migration")
    parser.add_argument("--sync-mirror", action="store_true", help="Synchronise vers Google Drive en fin de migration")
    parser.add_argument("--no-keep-awake", action="store_true", help="Desactive caffeinate pendant la migration")
    parser.add_argument("--sleep-after", action="store_true", help="Met le Mac en veille a la fin via pmset sleepnow")
    parser.add_argument("--sleep-grace-seconds", type=int, default=15, help="Delai avant mise en veille (defaut: 15s)")
    parser.add_argument("--no-sleep-on-error", action="store_true", help="Ne met pas en veille en cas d'erreur")
    args = parser.parse_args(argv)

    db_path = Path(args.db_path)
    log_path = Path(DEFAULT_LOG_FILE)
    guard = CaffeinateGuard(enabled=bool(args.apply and not args.no_keep_awake))
    guard.start()
    if guard.active:
        _log("☕ Anti-veille macOS actif (caffeinate -i -m -s) pendant la migration.", log_path)

    captured_exc: Exception | None = None
    interrupted = False
    try:
        if args.repair_compressed_vectors:
            repair_compressed_vectors(
                db_path=db_path,
                sync_mirror=bool(args.sync_mirror),
                log_path=log_path,
            )
        else:
            run_embedding_migration(
                db_path=db_path,
                cache_dir=args.cache_dir,
                model_name=args.model,
                threads=max(1, int(args.threads)),
                batch_size=max(1, int(args.batch_size)),
                ckpt_dir=Path(args.checkpoint_dir),
                apply=bool(args.apply),
                make_backup=not bool(args.no_backup),
                sync_mirror=bool(args.sync_mirror),
                log_path=log_path,
            )
    except KeyboardInterrupt:
        interrupted = True
        _log("⚠️ Migration interrompue par l'utilisateur.", log_path)
    except Exception as exc:
        captured_exc = exc
        _log(f"❌ Echec migration embedding : {exc}", log_path)
    finally:
        guard.release()

    if args.sleep_after and not interrupted:
        if captured_exc is not None and args.no_sleep_on_error:
            _log("⚠️ Mise en veille annulee suite a une erreur (--no-sleep-on-error).", log_path)
            return 1
        if is_indexing_lock_active(db_path):
            _log("⏳ Un verrou .indexing.lock externe est actif — mise en veille ignoree.", log_path)
        else:
            grace = max(0, int(args.sleep_grace_seconds))
            if grace > 0:
                _log(f"🌙 Mise en veille macOS dans {grace} s...", log_path)
                sleep_delay_fn(grace)
            ok_s, msg_s = sleep_fn()
            _log(f"🌙 Veille macOS : {msg_s}", log_path)
            if not ok_s and captured_exc is None:
                return 1

    return 1 if (captured_exc is not None or interrupted) else 0


if __name__ == "__main__":
    raise SystemExit(main())
