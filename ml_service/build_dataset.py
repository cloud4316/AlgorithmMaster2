#!/usr/bin/env python3
# Иванников Алексей Антонович
# ВКР «Разработка интеллектуальной веб-платформы для обучения с автоматической проверкой заданий на основе методов искусственного интеллекта и анализа данных успеваемости»
r"""Формирование набора данных solution_outcomes.csv из базы AlgorithmMaster.

Запускать на компьютере, где лежит db.sqlite3. База открывается только на чтение,
ничего в ней не меняется. В результат не попадают ФИО, логины, пароли и тексты
решений: студент заменяется псевдонимом (SHA-256 со случайной солью для каждой выгрузки).

Пример:
    python -m ml_service.build_dataset --db snapshot.sqlite3
"""
import argparse, bisect, csv, hashlib, math, os, secrets, sqlite3, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# Соответствие значений поля works_solution.status классам. При необходимости
# дополняется через --map "значение=correct|partial|wrong|skip".
DEFAULT_MAP = {
    "correct": "correct", "верно": "correct", "passed": "correct", "accepted": "correct",
    "partial": "partial", "partially_correct": "partial", "частично верно": "partial",
    "wrong": "wrong", "incorrect": "wrong", "failed": "wrong", "неверно": "wrong", "rejected": "wrong",
    "pending": "skip", "submitted": "skip", "new": "skip", "unchecked": "skip",
    "на проверке": "skip", "": "skip", None: "skip",
}

def parse_dt(s):
    if not s: return None
    s = str(s).replace("T", " ")
    for f in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try: return datetime.strptime(s[:26] if "." in s else s[:19], f)
        except ValueError: pass
    return None

def pseudonym(uid, salt):
    return hashlib.sha256(f"{salt}:{uid}".encode()).hexdigest()[:12]

class Series:
    """Отсортированные по времени события пользователя с накопленными суммами."""
    def __init__(self, items):  # items: [(dt, value)]
        items.sort(key=lambda x: x[0])
        self.t = [i[0] for i in items]
        self.cum = [0.0]
        for _, v in items: self.cum.append(self.cum[-1] + v)
    def count(self, before):
        return bisect.bisect_left(self.t, before)
    def total(self, before):
        return self.cum[self.count(before)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "local" / "new_outcomes.csv"))
    ap.add_argument("--map", action="append", default=[], help='например: "ok=correct"')
    a = ap.parse_args()

    smap = dict(DEFAULT_MAP)
    for m in a.map:
        k, v = m.rsplit("=", 1); smap[k.strip().lower()] = v.strip()
    # Соль живёт только во время одной выгрузки. Исторический файл не используем.
    salt = secrets.token_hex(32)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    if Path(a.out).exists():
        ap.error("Укажите новый путь для выгрузки. Файл уже существует.")

    con = sqlite3.connect(f"file:{os.path.abspath(a.db)}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    q = lambda sql, *p: con.execute(sql, p).fetchall()

    # --- решения ---
    sols = q("""SELECT id, student_id, work_id, submitted_at, created_at, score, status, attempt_number
                FROM works_solution""")
    statuses = defaultdict(int)
    for s in sols: statuses[(s["status"] or "").strip().lower() if s["status"] is not None else None] += 1
    print("Значения status в works_solution:", dict(statuses))
    unknown = [k for k in statuses if k not in smap]
    if unknown:
        print("\nНе известно, как трактовать статусы:", unknown)
        print('Запустите ещё раз, добавив, например:  --map "%s=correct"  (correct / partial / wrong / skip)' % unknown[0])
        sys.exit(2)

    works = {r["id"]: r for r in q("SELECT id, difficulty, language, max_score FROM works_practicalwork")}
    staff = {r["id"] for r in q("SELECT id FROM auth_user WHERE is_staff=1 OR is_superuser=1")}

    # --- события студентов ---
    def by_user(sql, fn):
        d = defaultdict(list)
        for r in q(sql):
            t, v = fn(r)
            if t is not None and r["user_id"] is not None: d[r["user_id"]].append((t, v))
        return {u: Series(i) for u, i in d.items()}

    pv_cnt = by_user("SELECT user_id, view_time, time_spent FROM works_pageview",
                     lambda r: (parse_dt(r["view_time"]), 1.0))
    pv_sec = by_user("SELECT user_id, view_time, time_spent FROM works_pageview",
                     lambda r: (parse_dt(r["view_time"]), float(r["time_spent"] or 0)))
    sess = by_user("SELECT user_id, start_time FROM works_usersession",
                   lambda r: (parse_dt(r["start_time"]), 1.0))
    lessons = by_user("SELECT user_id, completed, COALESCE(updated_at, created_at) AS t FROM works_lessonprogress",
                      lambda r: (parse_dt(r["t"]), 1.0 if r["completed"] else 0.0))
    qa_cnt = by_user("SELECT user_id, created_at, score, passed FROM works_quizattempt",
                     lambda r: (parse_dt(r["created_at"]), 1.0))
    qa_score = by_user("SELECT user_id, created_at, score, passed FROM works_quizattempt",
                       lambda r: (parse_dt(r["created_at"]), float(r["score"] or 0)))
    qa_pass = by_user("SELECT user_id, created_at, score, passed FROM works_quizattempt",
                      lambda r: (parse_dt(r["created_at"]), 1.0 if r["passed"] else 0.0))
    first_act = {}
    for d in (pv_cnt, sess):
        for u, s in d.items():
            if s.t: first_act[u] = min(first_act.get(u, s.t[0]), s.t[0])

    # --- проверенные решения в хронологическом порядке ---
    rows = []
    for s in sols:
        cls = smap[(s["status"] or "").strip().lower() if s["status"] is not None else None]
        t = parse_dt(s["submitted_at"]) or parse_dt(s["created_at"])
        if cls == "skip" or t is None or s["student_id"] in staff or s["work_id"] not in works: continue
        rows.append((t, s, cls))
    rows.sort(key=lambda x: x[0])

    stud_hist = defaultdict(list)      # student -> [(t, correct, score_share)]
    work_hist = defaultdict(list)      # work -> [(t, correct)]
    attempts = defaultdict(list)       # (student, work) -> [(t, correct, share)]
    out = []
    for t, s, cls in rows:
        u, w = s["student_id"], s["work_id"]; wk = works[w]
        correct = 1 if cls == "correct" else 0
        maxs = wk["max_score"] or 0
        share = (float(s["score"] or 0) / maxs) if maxs else 0.0
        h = stud_hist[u]
        n_prev = len(h); k = sum(x[1] for x in h)
        last3 = h[-3:]
        prev = attempts[(u, w)]
        wh = [x for x in work_hist[w]]
        others = [x[1] for x in wh if x[2] != u]
        first = first_act.get(u, t)
        def S(d): return d[u] if u in d else None
        f = lambda ser, fn: (fn(ser, t) if ser else 0.0)
        q_n = f(S(qa_cnt), lambda x, tt: x.total(tt))
        out.append({
            "student_hash": pseudonym(u, salt),
            "work_id": w,
            "submitted_date": t.strftime("%Y-%m-%d"),
            "prev_solutions": n_prev,
            "prev_correct_share": round((k + 1) / (n_prev + 2), 4),          # сглаживание Лапласа
            "last3_correct_share": round(sum(x[1] for x in last3) / len(last3), 4) if last3 else "",
            "prev_mean_score_share": round(sum(x[2] for x in h) / n_prev, 4) if n_prev else "",
            "attempt_no": len(prev) + 1,
            "prev_attempt_correct": prev[-1][1] if prev else "",
            "prev_attempt_score_share": round(prev[-1][2], 4) if prev else "",
            "minutes_since_prev_attempt": round((t - prev[-1][0]).total_seconds() / 60, 1) if prev else "",
            "others_correct_share": round(sum(others) / len(others), 4) if others else "",
            "difficulty": wk["difficulty"], "language": wk["language"], "max_score": maxs,
            "page_views": f(S(pv_cnt), lambda x, tt: x.total(tt)),
            "hours_on_site": round(f(S(pv_sec), lambda x, tt: x.total(tt)) / 3600, 3),
            "sessions": f(S(sess), lambda x, tt: x.total(tt)),
            "lessons_done": f(S(lessons), lambda x, tt: x.total(tt)),
            "quiz_attempts": q_n,
            "quiz_mean_score": round(f(S(qa_score), lambda x, tt: x.total(tt)) / q_n, 3) if q_n else "",
            "quiz_pass_share": round(f(S(qa_pass), lambda x, tt: x.total(tt)) / q_n, 4) if q_n else "",
            "hours_since_first_activity": round(max(0.0, (t - first).total_seconds() / 3600), 2),
            "hour_of_day": t.hour, "weekday": t.weekday(),
            "target_correct": correct,
        })
        stud_hist[u].append((t, correct, share)); attempts[(u, w)].append((t, correct, share))
        work_hist[w].append((t, correct, u))

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if not out:
        print("Нет проверенных решений: проверьте базу и значения status."); sys.exit(1)
    with open(a.out, "w", newline="", encoding="utf-8-sig") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(out[0].keys()), delimiter=";")
        wr.writeheader(); wr.writerows(out)
    n = len(out); pos = sum(r["target_correct"] for r in out)
    print(f"\nГотово: {a.out}")
    print(f"Решений: {n}; студентов: {len({r['student_hash'] for r in out})}; работ: {len({r['work_id'] for r in out})}")
    print(f"Доля верных: {pos / n * 100:.1f} %; период: {min(r['submitted_date'] for r in out)} — {max(r['submitted_date'] for r in out)}")

if __name__ == "__main__":
    main()
