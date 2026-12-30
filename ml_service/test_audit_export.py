"""Проверки на искусственной базе. Рабочие данные не используются."""
import json
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch
from django.test import SimpleTestCase
from . import audit_export as audit


class AuditTests(SimpleTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root/'тест #1.sqlite3'
        self.db = sqlite3.connect(self.source)
        self.addCleanup(self.db.close)
        self.db.executescript("""
        CREATE TABLE works_solution(id INTEGER PRIMARY KEY,student_id INTEGER,work_id INTEGER,submitted_at TEXT,status TEXT,body TEXT);
        CREATE TABLE works_practicalwork(id INTEGER PRIMARY KEY,language TEXT,difficulty TEXT,max_score INTEGER);
        INSERT INTO works_practicalwork VALUES(1,'python','medium',10),(2,'java','easy',10);
        INSERT INTO works_solution VALUES(61,1,1,'2026-03-01','checking','private-text'),
                                          (62,2,2,'2026-03-01','correct','private-text');
        """)
        self.db.executemany("INSERT INTO works_solution VALUES(?,?,1,?,?,'private-text')",
            [(i,90000+i%5,f'2026-03-01 09:{i:02d}:00',
              'correct' if i%2 else 'incorrect') for i in range(60)])
        self.db.commit()

    def test_counts_and_privacy(self):
        before = self.source.read_bytes()
        content,result = audit.audit_database(self.source)
        self.assertEqual(self.source.read_bytes(),before)
        self.assertEqual((result['rows'],result['correct'],result['students'],result['excluded']),
                         (60,30,5,2))
        self.assertEqual(result['fold_rows'],[12]*5)
        self.assertNotIn(b'private-text',content)
        self.assertNotIn('90000',audit.report(result))
        self.assertNotIn('sqlite3',audit.report(result))
        with patch.object(audit,'ROOT',self.root):
            first = audit.save(result,content)
            second = audit.save(result,content)
        self.assertNotEqual(first,second)
        self.assertEqual((first/'data.csv').read_bytes(),content)
        self.assertEqual(json.loads((first/'summary.json').read_text()),result)

    def test_wrong_schema(self):
        self.db.execute('DROP TABLE works_solution')
        with self.assertRaisesRegex(ValueError,'таблиц'):
            audit.audit_database(self.source)

    def test_empty(self):
        self.db.execute('DELETE FROM works_solution')
        self.db.commit()
        with self.assertRaisesRegex(ValueError,'подходит 0'):
            audit.audit_database(self.source)

    def test_wal_rejected(self):
        Path(str(self.source)+'-wal').touch()
        with self.assertRaisesRegex(ValueError,'резервная'):
            audit.audit_database(self.source)

    def test_changed_counts(self):
        content,result = audit.audit_database(self.source)
        expected = {key:result[key] for key in ('students','rows','correct','other','levels')}
        expected['correct'] += 1
        with self.assertRaisesRegex(ValueError,'не совпадает'):
            audit.check_csv(content,expected)

    def test_one_class(self):
        self.db.execute("UPDATE works_solution SET status='correct'")
        self.db.commit()
        with self.assertRaisesRegex(ValueError,'оба класса'):
            audit.audit_database(self.source)
