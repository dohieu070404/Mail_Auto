from contextlib import closing
import os
from pathlib import Path
import sqlite3
import string
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from maildesk import vault
from maildesk.domain import DONE, DRAFT, PENDING, Duplicate
from maildesk.report import export_confirmed
from maildesk.store import SCHEMA, Store, VERSION


class PasswordTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.sqlite3"

    def test_random_characters(self):
        samples = {vault.generate_password() for _ in range(100)}
        self.assertEqual(len(samples), 100)
        for value in samples:
            self.assertEqual(len(value), 20)
            self.assertTrue(value.isascii() and value.isprintable())
            for group in (string.ascii_lowercase, string.ascii_uppercase, string.digits, string.punctuation):
                self.assertTrue(set(group).intersection(value))

    def test_upgrade_v1_preserves_session_and_does_not_invent_password(self):
        with closing(sqlite3.connect(self.path)) as old:
            for sql in SCHEMA:
                old.execute(sql)
            old.execute("PRAGMA user_version=1")
            old.execute("""INSERT INTO accounts(id, actual, actual_key, state, created_at,
                updated_at, confirmed_at) VALUES(7,'olduser@gmail.com','olduser',?,?,?,?)""",
                (DONE, "2026-01-01", "2026-01-01", "2026-01-01"))
            old.execute("INSERT INTO session VALUES(1,'old',NULL,0,7)")
            old.commit()
        with closing(Store(self.path)) as db:
            self.assertEqual(db.db.execute("PRAGMA user_version").fetchone()[0], VERSION)
            self.assertEqual(db.session(), ("old", None, False, 7))
            self.assertEqual(db.get(7)["actual"], "olduser@gmail.com")
            self.assertFalse(db.get(7)["has_password"])
            with closing(sqlite3.connect(db.backup_path)) as backup:
                self.assertEqual(backup.execute("PRAGMA user_version").fetchone()[0], 1)
                self.assertEqual(backup.execute("SELECT count(*) FROM accounts").fetchone()[0], 1)

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI")
    def test_generated_password_lifecycle(self):
        with closing(Store(self.path)) as db:
            idx = db.add("qadraft1")
            def read():
                return db.read_password(idx, expected=db.get(idx)["updated_at"])
            first = read()
            self.assertEqual(len(first), 20)
            self.assertNotIn("password_dpapi", db.get(idx).keys())
            ids = db.import_rows([("", "qadraft2"), ("", "qa.draft1"), ("", "qadraft3")])
            self.assertEqual(len(ids), 2)
            others = [db.read_password(i, expected=db.get(i)["updated_at"]) for i in ids]
            self.assertEqual(len(set([first, *others])), 3)
            with self.assertRaises(Duplicate):
                db.add("qa.draft1")
            db.edit(idx, "qaedited")
            db.update(idx, PENDING)
            db.update(idx, DONE, "qaactual")
            self.assertEqual(read(), first)
            db.archive(idx)
            with self.assertRaises(ValueError):
                read()
            db.archive(idx, False)
            self.assertEqual(read(), first)
        with closing(Store(self.path)) as db:
            self.assertEqual(read(), first)
            stamp = db.get(idx)["updated_at"]
            value = "  Fake-QA-1234-Only!  "
            db.set_password(idx, value, expected=stamp)
            self.assertEqual(read(), value)
            with self.assertRaises(ValueError):
                db.set_password(idx, None, expected=stamp)
            with self.assertRaises(ValueError):
                db.read_password(idx, expected=stamp)
            self.assertFalse(db.rows(value))
            report = self.path.with_suffix(".xlsx")
            export_confirmed(db, report)
            with ZipFile(report) as package:
                xml = b"".join(package.read(f) for f in package.namelist())
            self.assertNotIn(b"Fake-QA-1234-Only", xml)
            self.assertNotIn(b"Fake-QA-1234-Only", self.path.read_bytes())
            self.assertNotIn(value, repr([dict(r) for r in db.history(idx)]))
            db.update(idx, DRAFT)
            self.assertFalse(db.get(idx)["has_password"])
            with self.assertRaises(ValueError):
                read()

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI")
    def test_dpapi_error_rolls_back_creation(self):
        with closing(Store(self.path)) as db:
            with patch.object(vault, "protect", side_effect=ValueError), self.assertRaises(ValueError):
                db.add("qadraft1")
            self.assertEqual(db.rows(), [])
            self.assertEqual(db.history(1), [])
            blob = vault.protect("mật khẩu giả", 1, "time")
            self.assertEqual(vault.unprotect(blob, 1, "time"), "mật khẩu giả")
            with self.assertRaises(ValueError):
                vault.unprotect(blob, 2, "time")
