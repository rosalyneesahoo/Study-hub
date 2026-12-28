import os
import re
import uuid
from contextlib import contextmanager

from flask import (Flask, Response, abort, flash, redirect, render_template,
                   request, send_from_directory, url_for)
from mysql.connector import Error as MySQLError
from mysql.connector import errorcode
from werkzeug.utils import secure_filename

from db_config import get_db_connection

app = Flask(__name__, template_folder="../templates")
app.config["SECRET_KEY"] = os.environ.get("STUDYHUB_SECRET_KEY", "dev-only-change-me")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB per upload

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "..", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------
PRIORITIES = ("Low", "Medium", "High")

# Palette keys a subject can use. The colours themselves live in the CSS.
SUBJECT_COLORS = ("teal", "amber", "blue", "rose", "violet", "green", "orange", "slate")

MAX_SUBJECT_NAME = 60
MAX_TITLE = 255
MAX_TOPIC = 100
MAX_TAG = 50
TEXT_EXTENSIONS = (
    ".txt", ".md", ".sql", ".py", ".js", ".ts", ".jsx", ".tsx",
    ".html", ".css", ".json", ".xml", ".yaml", ".yml", ".csv",
    ".java", ".c", ".cpp", ".h", ".sh", ".bat", ".log", ".ini", ".cfg", ".env"
)
ALLOWED_EXTENSIONS = TEXT_EXTENSIONS + (
    ".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".zip"
)


def extract_pdf_text(file_path):
    """Extract readable text from a PDF file using pypdf if installed."""
    try:
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        pages = []
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append(f"--- Page {idx} ---\n{txt}")
        return "\n\n".join(pages)
    except Exception:
        return ""


# ----------------------------------------------------------------------------
# Database helpers
# ----------------------------------------------------------------------------
@contextmanager
def db_cursor(commit=False):
    """Open a connection + dict cursor, always close them, roll back on error."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def slugify(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:80].strip("-")


def unique_slug(cursor, name):
    """Turn a subject name into a slug that is not used yet (c, c-2, c-3 ...)."""
    base = slugify(name) or f"subject-{uuid.uuid4().hex[:6]}"
    slug, n = base, 1
    while True:
        cursor.execute("SELECT 1 FROM subjects WHERE slug = %s", (slug,))
        if not cursor.fetchone():
            return slug
        n += 1
        suffix = f"-{n}"
        slug = base[: 80 - len(suffix)] + suffix


def clean_name(raw):
    """Trim and collapse inner whitespace."""
    return re.sub(r"\s+", " ", (raw or "")).strip()


def like_escape(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# ----------------------------------------------------------------------------
# Home page
# ----------------------------------------------------------------------------
def render_index(form_data=None, form_errors=None, status=200):
    selected_slug = request.args.get("subject", "all")
    search_query = request.args.get("q", "").strip()

    with db_cursor() as cursor:
        cursor.execute(
            """
            SELECT s.subject_id, s.name, s.slug, s.color, COUNT(n.note_id) AS note_count
            FROM subjects s
            LEFT JOIN study_notes n ON n.subject_id = s.subject_id
            GROUP BY s.subject_id, s.name, s.slug, s.color
            ORDER BY s.name
            """
        )
        subjects = cursor.fetchall()
        total_notes = sum(s["note_count"] for s in subjects)

        selected_subject = next((s for s in subjects if s["slug"] == selected_slug), None)
        if selected_subject is None:
            selected_slug = "all"

        sql = """
            SELECT n.*, s.name AS subject_name, s.slug AS subject_slug, s.color AS subject_color
            FROM study_notes n
            JOIN subjects s ON s.subject_id = n.subject_id
            WHERE 1=1
        """
        params = []

        if selected_subject:
            sql += " AND n.subject_id = %s"
            params.append(selected_subject["subject_id"])

        if search_query:
            like = f"%{like_escape(search_query)}%"
            sql += """
                AND (n.title LIKE %s OR n.topic LIKE %s OR n.content LIKE %s
                     OR s.name LIKE %s
                     OR n.note_id IN (SELECT note_id FROM note_tags WHERE tag_name LIKE %s))
            """
            params.extend([like] * 5)

        sql += " ORDER BY n.created_at DESC, n.note_id DESC"
        cursor.execute(sql, params)
        notes = cursor.fetchall()

        tags_by_note = {}
        if notes:
            placeholders = ", ".join(["%s"] * len(notes))
            cursor.execute(
                f"SELECT note_id, tag_name FROM note_tags WHERE note_id IN ({placeholders}) ORDER BY tag_id",
                [n["note_id"] for n in notes],
            )
            for row in cursor.fetchall():
                tags_by_note.setdefault(row["note_id"], []).append(row["tag_name"])

    for note in notes:
        note["tags"] = tags_by_note.get(note["note_id"], [])
        note["tags_display"] = ", ".join(note["tags"])

    return (
        render_template(
            "index.html",
            notes=notes,
            subjects=subjects,
            total_notes=total_notes,
            selected_slug=selected_slug,
            selected_subject=selected_subject,
            search_query=search_query,
            colors=SUBJECT_COLORS,
            open_manage=request.args.get("manage") == "1",
            form_data=form_data,
            form_errors=form_errors or [],
        ),
        status,
    )


@app.route("/", methods=["GET"])
def index():
    return render_index()


def back_to_index(manage=False):
    """Redirect home, keeping the subject filter the user was looking at."""
    args = {}
    current = request.form.get("return_subject", "")
    if current and current != "all":
        args["subject"] = current
    if manage:
        args["manage"] = 1
    return redirect(url_for("index", **args))


# ----------------------------------------------------------------------------
# Subjects
# ----------------------------------------------------------------------------
def validate_subject_fields():
    """Return (name, color, error_message)."""
    name = clean_name(request.form.get("name"))
    color = request.form.get("color", "slate")
    if not name:
        return name, color, "Give the subject a name."
    if len(name) > MAX_SUBJECT_NAME:
        return name, color, f"Subject names can be at most {MAX_SUBJECT_NAME} characters."
    if color not in SUBJECT_COLORS:
        color = "slate"
    return name, color, None


@app.route("/subjects/add", methods=["POST"])
def add_subject():
    name, color, error = validate_subject_fields()
    if error:
        flash(error, "error")
        return back_to_index(manage=True)

    try:
        with db_cursor(commit=True) as cursor:
            cursor.execute("SELECT 1 FROM subjects WHERE name = %s", (name,))
            if cursor.fetchone():
                flash(f'A subject called "{name}" already exists.', "error")
                return back_to_index(manage=True)
            slug = unique_slug(cursor, name)
            cursor.execute(
                "INSERT INTO subjects (name, slug, color) VALUES (%s, %s, %s)",
                (name, slug, color),
            )
    except MySQLError as err:
        if err.errno == errorcode.ER_DUP_ENTRY:  # lost a race with another request
            flash(f'A subject called "{name}" already exists.', "error")
            return back_to_index(manage=True)
        raise

    flash(f'Added subject "{name}".', "success")
    return back_to_index(manage=True)


@app.route("/subjects/<int:subject_id>/edit", methods=["POST"])
def edit_subject(subject_id):
    name, color, error = validate_subject_fields()
    if error:
        flash(error, "error")
        return back_to_index(manage=True)

    try:
        with db_cursor(commit=True) as cursor:
            cursor.execute("SELECT 1 FROM subjects WHERE subject_id = %s", (subject_id,))
            if not cursor.fetchone():
                flash("That subject no longer exists.", "error")
                return back_to_index(manage=True)
            cursor.execute(
                "SELECT 1 FROM subjects WHERE name = %s AND subject_id <> %s", (name, subject_id)
            )
            if cursor.fetchone():
                flash(f'A subject called "{name}" already exists.', "error")
                return back_to_index(manage=True)
            # The slug is left alone on purpose so existing links keep working.
            cursor.execute(
                "UPDATE subjects SET name = %s, color = %s WHERE subject_id = %s",
                (name, color, subject_id),
            )
    except MySQLError as err:
        if err.errno == errorcode.ER_DUP_ENTRY:
            flash(f'A subject called "{name}" already exists.', "error")
            return back_to_index(manage=True)
        raise

    flash(f'Saved changes to "{name}".', "success")
    return back_to_index(manage=True)


@app.route("/subjects/<int:subject_id>/delete", methods=["POST"])
def delete_subject(subject_id):
    return_subject = request.form.get("return_subject", "")
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            """
            SELECT s.name, s.slug, COUNT(n.note_id) AS note_count
            FROM subjects s
            LEFT JOIN study_notes n ON n.subject_id = s.subject_id
            WHERE s.subject_id = %s
            GROUP BY s.subject_id, s.name, s.slug
            """,
            (subject_id,),
        )
        subject = cursor.fetchone()
        if not subject:
            flash("That subject no longer exists.", "error")
            return back_to_index(manage=True)
        if subject["note_count"]:
            n = subject["note_count"]
            flash(
                f'"{subject["name"]}" still has {n} note{"s" if n != 1 else ""}. '
                "Move or delete them first.",
                "error",
            )
            return back_to_index(manage=True)
        try:
            cursor.execute("DELETE FROM subjects WHERE subject_id = %s", (subject_id,))
        except MySQLError as err:
            if err.errno in (errorcode.ER_ROW_IS_REFERENCED_2, errorcode.ER_ROW_IS_REFERENCED):
                flash(f'"{subject["name"]}" still has notes, so it was not deleted.', "error")
                return back_to_index(manage=True)
            raise

    flash(f'Deleted subject "{subject["name"]}".', "success")
    if return_subject == subject["slug"]:  # the filter we were on no longer exists
        return redirect(url_for("index", manage=1))
    return back_to_index(manage=True)


# ----------------------------------------------------------------------------
# Notes
# ----------------------------------------------------------------------------
def unused_filename(filename):
    """Never overwrite an earlier upload: notes.txt -> notes_1.txt -> notes_2.txt."""
    stem, ext = os.path.splitext(filename)
    candidate, n = filename, 0
    while os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], candidate)):
        n += 1
        candidate = f"{stem}_{n}{ext}"
    return candidate


@app.route("/notes/add", methods=["POST"])
def add_note():
    title = clean_name(request.form.get("title"))
    topic = clean_name(request.form.get("topic"))
    priority = request.form.get("priority", "Medium").strip()
    content = request.form.get("content", "").strip()
    raw_tags = request.form.get("tags", "").strip()
    subject_raw = request.form.get("subject_id", "").strip()

    errors = []
    if not title:
        errors.append("A title is required.")
    elif len(title) > MAX_TITLE:
        errors.append(f"The title can be at most {MAX_TITLE} characters.")
    if not topic:
        errors.append("A topic is required.")
    elif len(topic) > MAX_TOPIC:
        errors.append(f"The topic can be at most {MAX_TOPIC} characters.")
    if priority not in PRIORITIES:
        errors.append("Pick a priority: Low, Medium or High.")

    # De-duplicate tags case-insensitively, keep first spelling and order
    tags, seen = [], set()
    for t in (clean_name(t) for t in raw_tags.split(",")):
        if t and t.lower() not in seen:
            seen.add(t.lower())
            tags.append(t)
    if any(len(t) > MAX_TAG for t in tags):
        errors.append(f"Each tag can be at most {MAX_TAG} characters.")

    subject_id = int(subject_raw) if subject_raw.isdigit() else None
    if subject_id is None:
        errors.append("Choose a subject.")
    else:
        with db_cursor() as cursor:
            cursor.execute("SELECT 1 FROM subjects WHERE subject_id = %s", (subject_id,))
            if not cursor.fetchone():
                errors.append("That subject no longer exists. Choose another one.")

    if errors:
        return render_index(form_data=request.form, form_errors=errors, status=400)

    uploaded_file = request.files.get("note_file")
    saved_filename = None

    if uploaded_file and uploaded_file.filename:
        safe_name = secure_filename(uploaded_file.filename) or "upload"
        ext = os.path.splitext(safe_name)[1].lower()
        if ext and ext not in ALLOWED_EXTENSIONS:
            errors.append(f"File type '{ext}' is not supported. Allowed: PDF, TXT, MD, SQL, code, Office, images, or ZIP.")
            return render_index(form_data=request.form, form_errors=errors, status=400)

        saved_filename = unused_filename(safe_name)
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_filename)
        uploaded_file.save(file_path)

        if not content:
            if ext == ".pdf":
                extracted = extract_pdf_text(file_path)
                content = extracted if extracted else f"Attached PDF: {saved_filename} (scanned/image PDF — download to view)"
            elif ext in TEXT_EXTENSIONS:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()

    if not content:
        content = f"Uploaded file: {saved_filename}" if saved_filename else "(no content)"

    with db_cursor(commit=True) as cursor:
        cursor.execute(
            """
            INSERT INTO study_notes (subject_id, title, topic, priority, content, file_name)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (subject_id, title, topic, priority, content, saved_filename),
        )
        note_id = cursor.lastrowid
        if tags:
            cursor.executemany(
                "INSERT INTO note_tags (note_id, tag_name) VALUES (%s, %s)",
                [(note_id, t) for t in tags],
            )

    # Stay on the subject the note was saved into, so the new note is visible.
    with db_cursor() as cursor:
        cursor.execute("SELECT slug FROM subjects WHERE subject_id = %s", (subject_id,))
        row = cursor.fetchone()
    return redirect(url_for("index", subject=row["slug"] if row else "all", saved=1))


@app.route("/notes/<int:note_id>/star", methods=["POST"])
def toggle_star(note_id):
    with db_cursor(commit=True) as cursor:
        cursor.execute(
            "UPDATE study_notes SET is_starred = NOT is_starred WHERE note_id = %s", (note_id,)
        )
    return back_to_index()


@app.route("/notes/<int:note_id>/delete", methods=["POST"])
def delete_note(note_id):
    with db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM study_notes WHERE note_id = %s", (note_id,))
    return back_to_index()


@app.errorhandler(413)
def file_too_large(_err):
    flash("That file is larger than 10 MB. Attach a smaller one.", "error")
    return redirect(url_for("index"))


@app.route("/uploads/<path:filename>", methods=["GET"])
def uploaded_file(filename):
    safe_name = os.path.basename(filename)
    full_path = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)
    if not os.path.isfile(full_path):
        abort(404)
    return send_from_directory(app.config["UPLOAD_FOLDER"], safe_name)


@app.route("/health", methods=["GET"])
def health_check():
    return Response("OK - MySQL Study Hub Active", mimetype="text/plain")


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=os.environ.get("STUDYHUB_DEBUG", "1") == "1",
    )
