Study Hub v3 (MySQL + Python Flask)

What is new in v3: subjects are no longer hard-coded. You can add, rename,
recolour and delete subjects from the app (click "+ Subjects" under the header),
and every note belongs to one subject.

How it works (the industry-standard way to model this):
  - A `subjects` table holds one row per subject.
  - `study_notes.subject_id` is a foreign key to it (replacing the old
    DBMS / Full-Stack ENUM). Adding a subject is just an INSERT, no schema change.
  - A subject that still has notes cannot be deleted (ON DELETE RESTRICT), so
    you can never orphan notes by accident.
  - Subject names are unique (case-insensitive). Each has a stable URL slug,
    e.g. /?subject=operating-systems

SETUP: fresh install
1. Run database/schema.sql in MySQL Workbench or the MySQL CLI.
2. Set your MySQL password, either by editing app/db_config.py (replace
   'your_mysql_password') or with an environment variable (preferred):
       Windows (cmd):   set STUDYHUB_DB_PASSWORD=yourpassword
       Mac/Linux:       export STUDYHUB_DB_PASSWORD=yourpassword
   Other optional variables: STUDYHUB_DB_HOST, STUDYHUB_DB_PORT,
   STUDYHUB_DB_USER, STUDYHUB_DB_NAME, STUDYHUB_SECRET_KEY, STUDYHUB_DEBUG (0 or 1).
3. In a terminal inside app/ :   pip install -r requirements.txt
4. Start the server:              python server.py
5. Open http://127.0.0.1:5000

SETUP: upgrading an existing v1/v2 database (keeps all your notes)
1. Back up first:  mysqldump -u root -p study_hub_db > study_hub_backup.sql
2. Run database/migrate_v2_to_v3.sql ONCE. It creates the subjects table,
   converts every note's old track into a subject_id, and drops the old column.
   (Do not run schema.sql on top of an existing database.)
3. Continue from step 2 of the fresh install above.

Notes
- v3 is not compatible with v1/v2 code once migrated. Run only one version at a
  time: all use port 5000.
- Supports PDF (.pdf with automatic text extraction via pypdf), plain text
  (.txt, .md, .csv, .json, .yaml), source code (.sql, .py, .js, .java, .c, .cpp),
  Office files (.docx, .pptx, .xlsx), images, and .zip archives.
- Attached files can be opened or downloaded directly from each note card.
- Uploads over 10 MB are rejected, and a re-uploaded file name is never
  overwritten (notes.txt -> notes_1.txt).
- For anything beyond local use, set STUDYHUB_DEBUG=0 and a real STUDYHUB_SECRET_KEY.
