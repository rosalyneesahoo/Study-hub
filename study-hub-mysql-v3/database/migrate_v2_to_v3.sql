-- Upgrade an existing v1/v2 study_hub_db (with notes you want to keep) to v3.
-- Run this ONCE. It converts the old study_notes.track ENUM into the new
-- subjects table + subject_id foreign key, preserving every note.
-- Tip: take a backup first:  mysqldump -u root -p study_hub_db > study_hub_backup.sql

USE study_hub_db;

START TRANSACTION;

CREATE TABLE IF NOT EXISTS subjects (
    subject_id INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(60) NOT NULL,
    slug       VARCHAR(80) NOT NULL,
    color      VARCHAR(20) NOT NULL DEFAULT 'slate',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_subjects_name UNIQUE (name),
    CONSTRAINT uq_subjects_slug UNIQUE (slug)
);

INSERT IGNORE INTO subjects (name, slug, color) VALUES
    ('DBMS',       'dbms',       'teal'),
    ('Full Stack', 'full-stack', 'amber');

COMMIT;

-- ALTER TABLE commits implicitly in MySQL, so these run as separate steps.
ALTER TABLE study_notes ADD COLUMN subject_id INT NULL AFTER note_id;

UPDATE study_notes n
JOIN subjects s ON s.slug = CASE n.track WHEN 'DBMS' THEN 'dbms' ELSE 'full-stack' END
SET n.subject_id = s.subject_id;

ALTER TABLE study_notes
    MODIFY subject_id INT NOT NULL,
    ADD CONSTRAINT fk_notes_subject FOREIGN KEY (subject_id)
        REFERENCES subjects(subject_id) ON DELETE RESTRICT,
    ADD INDEX idx_notes_subject (subject_id),
    ADD INDEX idx_notes_created (created_at),
    DROP COLUMN track;

ALTER TABLE note_tags ADD INDEX idx_tags_note (note_id);
