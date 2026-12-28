# Document Management System

## Overview
A central place to upload, organise, search, download and version business documents.

**Stack:** FastAPI, PostgreSQL, SQLAlchemy, Alembic, local file storage, HTML/CSS/JavaScript.

**Features:** upload (PDF, DOCX, TXT, CSV, up to 10 MB), folder upload, categories, Active/Archived status, search, filters, pagination, version history and download.

## Setup
1. Install Python and PostgreSQL, then create a database named `document_db`.
2. Create `Backend/.env`:
   ```
   DATABASE_URL=postgresql+psycopg://postgres:yourpassword@localhost:5432/document_db
   ```
3. In the project folder:
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   cd Backend
   pip install -r requirements.txt
   alembic upgrade head
   fastapi dev app/main.py
   ```
4. In a second terminal:
   ```powershell
   cd frontend
   python -m http.server 5500
   ```
5. Open the app at http://127.0.0.1:5500 (API docs: http://127.0.0.1:8000/docs).

## API list
| Method | URL | Purpose |
|---|---|---|
| POST | /categories | Create category |
| GET | /categories | List categories |
| PUT | /categories/{id} | Rename category |
| DELETE | /categories/{id} | Delete unused category |
| POST | /documents | Upload document |
| GET | /documents | Search, filter, paginate |
| GET | /documents/{id} | Document details |
| PATCH | /documents/{id} | Rename, archive, set category |
| DELETE | /documents/{id} | Delete document and files |
| GET | /documents/{id}/download | Download latest version |
| POST | /documents/{id}/versions | Upload new version |
| GET | /documents/{id}/versions | Version history |
| GET | /documents/{id}/versions/latest | Latest version details |
| GET | /documents/{id}/versions/{number}/download | Download a version |

List filters: `search`, `category_id`, `file_type`, `uploaded_from`, `uploaded_to`, `page`, `size`.

## Sample requests and responses
**Create category:** `POST /categories`
```json
{ "name": "Invoices" }
```
Response `201`:
```json
{ "name": "Invoices", "id": 1 }
```

**Upload:** `POST /documents` (form-data, key `file`). Response `201`:
```json
{
  "id": 1,
  "name": "report.pdf",
  "category_id": null,
  "status": "active",
  "created_at": "2026-12-28T10:00:00",
  "versions": [
    { "version_number": 1, "file_type": ".pdf", "file_size": 48213, "uploaded_at": "2026-12-28T10:00:00" }
  ]
}
```

**Search:** `GET /documents?search=report&page=1&size=10` returns `total`, `page`, `size` and `items`.

**Error:** `GET /documents/999` returns `404`:
```json
{ "detail": "Document not found" }
```

## Database design
| Table | Columns |
|---|---|
| categories | id (PK), name (unique) |
| documents | id (PK), name, category_id (FK), status, created_at |
| document_versions | id (PK), document_id (FK), version_number, stored_filename, file_type, file_size, uploaded_at |

One category has many documents. One document has many versions. `(document_id, version_number)` is unique.

## Development considerations
- Files are saved under random UUID names, so equal names never overwrite each other.
- File type (by extension) and size are validated; empty files and out-of-range values are refused.
- Secrets are kept in `.env`, which is not committed.
- Database changes are made through Alembic migrations.
- Current limits: no login or permissions, file contents are not inspected, and files are stored on one machine. If a database save fails after a file is written, that file is left behind.

## System design concepts
- **Client-server:** the browser talks to a REST API; only the API reaches the database.
- **Layered structure:** routers, services, models and schemas have separate jobs.
- **Metadata and file separation:** details in PostgreSQL, files in storage.
- **Concurrency control:** a row lock and a unique rule protect version numbers.
- **Pagination:** results are returned in small pages.
- **Scaling later:** cloud storage, authentication, database indexes and several API instances.

## Tests
Create a database named `document_test` (its tables are erased by the tests), then run from `Backend`:
```powershell
python -m pytest
```