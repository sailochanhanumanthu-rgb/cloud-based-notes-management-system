import io
import tempfile
import unittest
from pathlib import Path

from app import create_app


class CampusNotesTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.app = create_app({
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "DATABASE": str(root / "test.sqlite3"),
            "UPLOAD_FOLDER": str(root / "uploads"),
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def csrf(self):
        self.client.get("/register")
        with self.client.session_transaction() as sess:
            return sess["csrf_token"]

    def register(self):
        token = self.csrf()
        response = self.client.post("/register", data={
            "csrf_token": token,
            "full_name": "Test Student",
            "email": "student@example.edu",
            "password": "correct-horse-battery",
            "department": "Computer Science",
            "semester": "5",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        return response

    def test_register_and_login(self):
        self.register()
        response = self.client.post("/logout", data={"csrf_token": self.csrf()}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        token = self.csrf()
        response = self.client.post("/login", data={
            "csrf_token": token,
            "email": "student@example.edu",
            "password": "correct-horse-battery",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Explore", response.data)

    def test_upload_search_download_and_delete(self):
        self.register()
        token = self.csrf()
        response = self.client.post("/upload", data={
            "csrf_token": token,
            "title": "Data Structures Unit 2",
            "subject": "Data Structures",
            "description": "Trees and graphs revision notes",
            "department": "Computer Science",
            "semester": "5",
            "note_file": (io.BytesIO(b"sample study notes"), "unit-two.txt"),
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Data Structures Unit 2", response.data)

        response = self.client.get("/?q=Trees")
        self.assertIn(b"Data Structures Unit 2", response.data)

        with self.app.app_context():
            from flask import current_app
            import sqlite3
            db = sqlite3.connect(current_app.config["DATABASE"])
            note_id = db.execute("SELECT id FROM notes").fetchone()[0]
            db.close()

        response = self.client.get(f"/notes/{note_id}/download")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, b"sample study notes")

        response = self.client.post(
            f"/notes/{note_id}/delete",
            data={"csrf_token": self.csrf()}, follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"haven't shared any notes", response.data)

    def test_rejects_unsupported_file_type(self):
        self.register()
        response = self.client.post("/upload", data={
            "csrf_token": self.csrf(),
            "title": "Unknown file",
            "subject": "Testing",
            "department": "Computer Science",
            "semester": "5",
            "note_file": (io.BytesIO(b"nope"), "malware.exe"),
        }, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Unsupported file type", response.data)


if __name__ == "__main__":
    unittest.main()
