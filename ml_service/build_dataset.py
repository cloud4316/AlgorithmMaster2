"""Формирование локальной выборки без идентификаторов и будущих событий.

Автор: Алексей Антонович Иванников.
Тема ВКР: Разработка интеллектуальной веб-платформы для обучения с автоматической
проверкой заданий на основе методов искусственного интеллекта и анализа данных успеваемости.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from datetime import datetime, timezone
from bisect import bisect_left
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import sqlite3

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LABELS = {'correct': 1, 'incorrect': 0, 'partially_correct': 0}
FEATURE_NAMES = (
    "prior_submissions", "prior_same_work_submissions", "prior_distinct_works",
    "submissions_1d", "submissions_7d", "submissions_30d",
    "hours_since_last_submission", "prior_auto_checks", "prior_auto_mean_score",
    "prior_auto_last_score", "prior_same_work_checks", "prior_same_work_mean_score",
    "prior_quiz_attempts", "prior_quiz_mean_score", "prior_quiz_pass_rate",
    "quiz_attempts_7d", "pageviews_1d", "pageviews_7d", "pageviews_30d",
    "session_starts_7d", "session_starts_30d",
)
CSV_FIELDS = ("student_key", "event_day", *FEATURE_NAMES, "target")
DATASET_FORMAT = 1

def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def time_value(value):
    """Django хранит naive UTC в SQLite при USE_TZ=True."""
    dt = datetime.fromisoformat(value) if isinstance(value, str) else value
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()

def _readonly(path, snapshot=False):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError("Нужен файл SQLite.")
    if snapshot and (Path(str(path) + "-wal").exists() or Path(str(path) + "-journal").exists()):
        raise ValueError("Снимок не изолирован: обнаружен WAL/rollback journal.")
    uri = path.as_uri() + "?mode=ro" + ("&immutable=1" if snapshot else "")
    con = sqlite3.connect(uri, uri=True, timeout=5)
    con.execute("PRAGMA query_only=ON")
    return con

def _history(con, student_id=None):
    """Извлекаются только числовые поля и UTC-метки. Тексты и учетные данные не запрашиваются."""
    args = () if student_id is None else (int(student_id),)
    cond = "" if student_id is None else " WHERE student_id=?"
    sub = defaultdict(list)
    targets = []
    for sid, wid, ts, status in con.execute(
        "SELECT student_id, work_id, submitted_at, status FROM works_solution"
        + cond + " ORDER BY submitted_at, id", args
    ):
        t = time_value(ts)
        sub[sid].append((t, wid))
        if status in LABELS:
            targets.append((sid, wid, t, LABELS[status]))
    auto = defaultdict(list)
    seen = set()
    # Завершенная автоматическая проверка, а не итоговая оценка без даты.
    q = (
        "SELECT s.student_id, s.work_id, c.solution_id, c.completed_at, c.score "
        "FROM works_codecheck c JOIN works_solution s ON c.solution_id=s.id "
        "WHERE c.status='completed' AND c.check_type='auto' AND c.completed_at IS NOT NULL "
        "AND c.completed_at>=s.submitted_at AND c.score BETWEEN 0 AND 100 "
    )
    if student_id is not None:
        q += "AND s.student_id=? "
    q += "ORDER BY c.completed_at, c.id"
    for sid, wid, sol_id, ts, score in con.execute(q, args):
        # Повторные проверки одной отправки не увеличивают число наблюдений.
        if sol_id not in seen:
            auto[sid].append((time_value(ts), wid, score))
            seen.add(sol_id)
    quiz = defaultdict(list)
    page = defaultdict(list)
    sessions = defaultdict(list)
    extra = "" if student_id is None else " WHERE user_id=?"
    for sid, ts, score, passed in con.execute(
        "SELECT user_id, created_at, score, passed FROM works_quizattempt" + extra
        + " ORDER BY created_at, id", args
    ):
        quiz[sid].append((time_value(ts), float(score), bool(passed)))
    for sid, ts in con.execute(
        "SELECT user_id, view_time FROM works_pageview" + extra + " ORDER BY view_time, id", args
    ):
        page[sid].append(time_value(ts))
    for sid, ts in con.execute(
        "SELECT user_id, start_time FROM works_usersession" + extra + " ORDER BY start_time, id", args
    ):
        sessions[sid].append(time_value(ts))
    # Сортировка по абсолютному UTC даже для разных форматов меток времени.
    for mapping in (sub, auto, quiz, page, sessions):
        for series in mapping.values():
            series.sort()
    return targets, sub, auto, quiz, page, sessions

def _before(series, at):
    return series[:bisect_left(series, (at,))]

def _count_since(times, at, days):
    return bisect_left(times, at) - bisect_left(times, at - 86400 * days)

def _average(values):
    return sum(values) / len(values) if values else -1.0

def _features(history, sid, wid, at):
    _, sub, auto, quiz, page, sessions = history
    previous = _before(sub.get(sid, []), at)
    prevtimes = [v[0] for v in previous]
    checks = _before(auto.get(sid, []), at)
    checked_same = [v[2] for v in checks if v[1] == wid]
    prior_quiz = _before(quiz.get(sid, []), at)
    quiz_times = [v[0] for v in prior_quiz]
    pvtimes = page.get(sid, [])
    stimes = sessions.get(sid, [])
    values = (
        len(previous), sum(v[1] == wid for v in previous), len({v[1] for v in previous}),
        *(_count_since(prevtimes, at, d) for d in (1, 7, 30)),
        min((at - prevtimes[-1]) / 3600, 24 * 365) if prevtimes else -1.0,
        len(checks), _average([v[2] for v in checks]), checks[-1][2] if checks else -1.0,
        len(checked_same), _average(checked_same),
        len(prior_quiz), _average([v[1] for v in prior_quiz]),
        _average([int(v[2]) for v in prior_quiz]),
        _count_since(quiz_times, at, 7),
        *(_count_since(pvtimes, at, d) for d in (1, 7, 30)),
        *(_count_since(stimes, at, d) for d in (7, 30)),
    )
    return {k: round(float(v), 6) for k, v in zip(FEATURE_NAMES, values, strict=True)}

def features_for_student(student_id, work_id, db_path, at=None, snapshot=False):
    """Признаки одного ученика: обычный read-only режим для действующей БД;
    immutable допустим только для локального неизменяемого снимка."""
    if not isinstance(student_id, int) or isinstance(student_id, bool) or student_id <= 0:
        raise ValueError("Некорректный идентификатор студента.")
    if not isinstance(work_id, int) or isinstance(work_id, bool) or work_id <= 0:
        raise ValueError("Некорректный идентификатор практической работы.")
    at = datetime.now(timezone.utc) if at is None else at
    con = _readonly(db_path, snapshot=snapshot)
    try:
        # Единственный последовательный snapshot транзакции.
        con.execute("BEGIN")
        return _features(_history(con, student_id), student_id, work_id, time_value(at))
    finally:
        con.close()

def build_dataset(db_path, output_path, cutoff=None, *, data_kind="local_snapshot_unverified", verified_snapshot_sha256=None):
    """Выгрузка локальной выборки. HMAC-ключ одноразовый, не записывается.
    Сохраненный CSV позволяет воспроизвести обучение и разделение, но
    при повторной выгрузке HMAC-метки изменятся намеренно.
    """
    db_path = Path(db_path).resolve(strict=True)
    if not db_path.is_relative_to(PROJECT_ROOT):
        raise ValueError("Разрешён только снимок базы внутри рабочей копии.")
    out = Path(output_path).resolve()
    if not out.is_relative_to(PROJECT_ROOT / "ml_service" / "local_data"):
        raise ValueError("Выгрузка доступна только в ml_service/local_data.")
    if out.suffix.lower() != ".csv":
        raise ValueError("Нужен CSV.")
    meta_path = out.with_name(out.stem + "_metadata.json")
    if out.exists() or meta_path.exists():
        raise FileExistsError("Файл существует: создайте отдельную версию выборки.")
    if data_kind not in ("local_snapshot_unverified", "local_snapshot_real", "synthetic_demo"):
        raise ValueError("Неизвестный тип происхождения данных.")
    before_hash = sha256_file(db_path)
    if data_kind == "local_snapshot_real" and verified_snapshot_sha256 != before_hash:
        raise ValueError("Для real требуется явное подтверждение SHA-256 выбранного оператором снимка.")
    if data_kind != "local_snapshot_real" and verified_snapshot_sha256 is not None:
        raise ValueError("Подтверждённый hash применяется только к выбранному оператором реальному снимку.")
    con = _readonly(db_path, snapshot=True)
    try:
        history = _history(con)
    finally:
        con.close()
    if before_hash != sha256_file(db_path):
        raise RuntimeError("Снимок базы изменился в процессе извлечения.")
    targets, sub, *_ = history
    cutoff_ts = time_value(cutoff) if cutoff is not None else None
    if cutoff_ts is not None:
        targets = [row for row in targets if row[2] < cutoff_ts]
    if not targets:
        raise ValueError("В выбранном интервале нет размеченных решений.")
    targets.sort(key=lambda t: t[2])
    start_day = datetime.fromtimestamp(targets[0][2], timezone.utc).date()
    # Новый ключ не покидает память и не попадает в отчёт, код или метаданные.
    key = secrets.token_bytes(32)
    rows = []
    for sid, wid, t, target in targets:
        pseudonym = hmac.new(key, b"algorithm-master-student-v1:" + str(sid).encode(), hashlib.sha256).hexdigest()
        day = (datetime.fromtimestamp(t, timezone.utc).date() - start_day).days
        rows.append({"student_key": pseudonym, "event_day": day, **_features(history, sid, wid, t), "target": target})
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    submitted = sum(sum(cutoff_ts is None or t < cutoff_ts for t, _ in series) for series in sub.values())
    meta = {
        "dataset_format": DATASET_FORMAT,
        "source_kind": data_kind,
        "source_kind_basis": "operator_selected_hash_verified" if data_kind == "local_snapshot_real" else "operator_declared_not_attested",
        "operator_verified_snapshot_sha256": verified_snapshot_sha256,
        "provenance_note": "Local operator declaration and byte-integrity check; not independent attestation of real data provenance.",
        "source_sha256": before_hash,
        "dataset_sha256": sha256_file(out),
        "rows": len(rows),
        "students": len({r["student_key"] for r in rows}),
        "work_count": len({wid for _, wid, _, _ in targets}),
        "submitted_count": submitted,
        "excluded_unlabeled": submitted - len(rows),
        "positive_count": sum(r["target"] for r in rows),
        "positive_rate": sum(r["target"] for r in rows) / len(rows),
        "first_date_utc": str(start_day),
        "last_date_utc": str(datetime.fromtimestamp(targets[-1][2], timezone.utc).date()),
        "cutoff_exclusive_utc": cutoff,
        "features": list(FEATURE_NAMES),
        "privacy": "pseudonymized_local_only; HMAC secret not persisted; no raw identifiers, texts, or exact timestamps in CSV",
        "label": "correct=1; incorrect/partially_correct=0; other statuses excluded",
        "temporal_policy": "only events strictly earlier than submission; first completed auto-check; no un-timestamped final historical statuses",
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return meta

def main():
    parser = argparse.ArgumentParser(description="Сформировать локальную псевдонимизированную выборку.")
    parser.add_argument("--db", type=Path, default=PROJECT_ROOT / "db.sqlite3")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cutoff", help="Исключающая UTC-граница ISO, например 2026-11-14T00:00:00+00:00")
    parser.add_argument("--data-kind", choices=("local_snapshot_unverified", "local_snapshot_real", "synthetic_demo"),
                        default="local_snapshot_unverified", help="Явно указать происхождение; по умолчанию не аттестовано.")
    parser.add_argument("--verified-snapshot-sha256", help="SHA-256 заранее проверенного оператором снимка, только для local_snapshot_real.")
    args = parser.parse_args()
    print(json.dumps(build_dataset(args.db, args.output, args.cutoff, data_kind=args.data_kind,
                                   verified_snapshot_sha256=args.verified_snapshot_sha256), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
