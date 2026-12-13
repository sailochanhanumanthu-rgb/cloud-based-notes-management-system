# NoteNest — Cloud Based Notes Management System for Campus

A full-stack academic project prototype that gives a college community one organised place to upload, discover, download and manage study notes. It is built with Python Flask, SQLite, HTML, CSS and JavaScript.

## Features

- **Student accounts:** Register and sign in with a name, email, department and semester. Passwords are stored as secure hashes.
- **Shared campus library:** Signed-in students can browse the notes contributed by other users.
- **Upload study material:** Add a title, subject, description, department and semester, then attach a file.
- **Search and filters:** Search note titles, subjects, descriptions and filenames; filter by department and semester.
- **My uploads:** View your own contributions, see download counts, download a file again or delete your upload.
- **File handling:** Supports PDF, DOC, DOCX, PPT, PPTX, ODT and TXT files up to 20 MB. Stored filenames are randomised rather than using the user's original filename.
- **Security basics:** Password hashing, parameterised SQL, session-based authentication, CSRF checks on forms, authenticated downloads and ownership checks for deletion.
- **Responsive interface:** Works on desktop and mobile browser sizes.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript, Jinja templates |
| Backend | Python 3.10+ and Flask |
| Database | SQLite |
| File storage | Server-side upload directory |
| Production WSGI server | Waitress |

## Run on Windows

1. Install **Python 3.10 or newer**. During installation, select **Add Python to PATH**.
2. Extract the ZIP file.
3. Open the extracted `campus_notes_management` folder.
4. Double-click `run_windows.bat`.
5. The script creates a virtual environment and installs the dependencies on the first run. Internet access is needed for this initial installation.
6. Open `http://127.0.0.1:5000` in your browser if it does not open automatically.
7. Create an account, sign in, upload a sample notes file, then search and download it.

To stop the application, return to the command window and press **Ctrl + C**.

## Run on macOS / Linux

```bash
chmod +x run_mac_linux.sh
./run_mac_linux.sh
```

Then open `http://127.0.0.1:5000`.

## Run manually

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

## Project structure

```text
campus_notes_management/
├── app.py                  # Flask routes, authentication, database and uploads
├── app/
│   ├── templates/          # HTML pages
│   └── static/             # CSS and JavaScript
├── tests/                  # Automated application tests
├── requirements.txt
├── run_windows.bat
├── run_mac_linux.sh
├── Procfile                # WSGI start command for hosting platforms
├── render.yaml             # Example Render deployment configuration
├── .gitignore
└── README.md
```

## Run the tests

Install the requirements, then run:

```bash
python -m unittest discover -s tests -v
```

The tests cover account registration/login, uploading and searching a note, downloading and deleting an owned note, and rejecting unsupported file extensions.

## Cloud deployment notes

The project includes a `Procfile` and a sample `render.yaml` for a cloud-hosted demonstration. For a real deployment, configure a persistent disk or managed object storage for uploaded files and a managed database such as PostgreSQL. The default SQLite database and local upload directory are suitable for a classroom/demo setup; they are not shared storage for multiple application instances. Set a strong `SECRET_KEY` environment variable before deployment, use HTTPS, set an upload policy appropriate for your institution, and add malware scanning and institutional access controls before production use.

If deploying on Render, review the service and persistent-disk pricing/availability in your account. A deployment without persistent storage may lose the uploaded notes and SQLite database when the instance is replaced.

## Academic project scope

This repository is a functional prototype for demonstration and academic evaluation. It does not integrate with a college Single Sign-On system, does not verify that an email belongs to a particular institution, and does not include automated file malware scanning or a managed cloud storage provider. Those can be added as future enhancements.

## Suggested demo flow

1. Register as a student from one department and semester.
2. Upload a PDF or TXT notes file with a subject and description.
3. Sign out and register a second test account.
4. Search for the uploaded subject or a keyword from the description.
5. Download the note and verify the download count on the original uploader's **My uploads** page.
6. Sign back in as the uploader and delete the sample note.

## License

This project is provided for educational use. Add your institution's required license or attribution notice if applicable.
