import tempfile
import unittest
from pathlib import Path

import database.db as db
from database.db import query
from utils.auth import register_user, verify_user


class DatabaseAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = db.DB_PATH
        db.DB_PATH = Path(self.temp_dir.name) / "test.sqlite3"
        db.initialize_database()

    def tearDown(self):
        db.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_seed_data_and_role_accounts(self):
        self.assertEqual(len(query("SELECT id FROM users")), 4)
        self.assertEqual(len(query("SELECT id FROM properties")), 3)
        self.assertEqual(len(query("SELECT id FROM rental_agreements")), 1)
        self.assertEqual(verify_user("tenant@smartrent.demo", "Tenant123!")["role"], "tenant")
        self.assertEqual(verify_user("admin@smartrent.demo", "wrong-password"), None)

    def test_registration_hashes_password(self):
        register_user("Casey Park", "casey@example.test", "A-strong-password", "landlord")
        stored = query("SELECT password_hash FROM users WHERE email=?", ("casey@example.test",))[0]["password_hash"]
        self.assertNotEqual(stored, "A-strong-password")
        self.assertTrue(stored.startswith("$2"))
        self.assertEqual(verify_user("casey@example.test", "A-strong-password")["role"], "landlord")

    def test_admin_cannot_be_self_registered(self):
        with self.assertRaises(ValueError):
            register_user("Unauthorized", "admin2@example.test", "A-strong-password", "admin")


if __name__ == "__main__":
    unittest.main()
