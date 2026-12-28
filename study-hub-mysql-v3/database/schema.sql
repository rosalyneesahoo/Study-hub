-- Study Hub v3 schema (fresh install)
-- Subjects are rows in their own table, so new ones can be added from the app
-- without touching the schema. If you already have a v1/v2 database with data,
-- run database/migrate_v2_to_v3.sql instead of this file.

CREATE DATABASE IF NOT EXISTS study_hub_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE study_hub_db;

-- Lookup table: one row per subject (DBMS, Full Stack, Operating Systems, ...)
CREATE TABLE IF NOT EXISTS subjects (
    subject_id INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(60) NOT NULL,
    slug       VARCHAR(80) NOT NULL,                 -- stable value used in URLs (?subject=dbms)
    color      VARCHAR(20) NOT NULL DEFAULT 'slate', -- palette key, see the app
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_subjects_name UNIQUE (name),
    CONSTRAINT uq_subjects_slug UNIQUE (slug)
);

CREATE TABLE IF NOT EXISTS study_notes (
    note_id    INT AUTO_INCREMENT PRIMARY KEY,
    subject_id INT NOT NULL,
    title      VARCHAR(255) NOT NULL,
    topic      VARCHAR(100) NOT NULL,
    priority   ENUM('Low', 'Medium', 'High') NOT NULL DEFAULT 'Medium',
    content    LONGTEXT NOT NULL,
    file_name  VARCHAR(255) NULL,
    is_starred BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    -- RESTRICT: a subject that still has notes cannot be deleted by accident
    CONSTRAINT fk_notes_subject FOREIGN KEY (subject_id)
        REFERENCES subjects(subject_id) ON DELETE RESTRICT,
    INDEX idx_notes_subject (subject_id),
    INDEX idx_notes_created (created_at)
);

CREATE TABLE IF NOT EXISTS note_tags (
    tag_id   INT AUTO_INCREMENT PRIMARY KEY,
    note_id  INT NOT NULL,
    tag_name VARCHAR(50) NOT NULL,
    CONSTRAINT fk_tags_note FOREIGN KEY (note_id)
        REFERENCES study_notes(note_id) ON DELETE CASCADE,
    INDEX idx_tags_note (note_id)
);

-- Starter data (safe to delete or rename from the app)
INSERT IGNORE INTO subjects (name, slug, color) VALUES
    ('DBMS',       'dbms',       'teal'),
    ('Full Stack', 'full-stack', 'amber');

-- Sample notes (run once; re-running this file adds them again)
INSERT INTO study_notes (subject_id, title, topic, priority, content, is_starred) VALUES
((SELECT subject_id FROM subjects WHERE slug = 'dbms'),
 'Normalization 1NF to BCNF', 'Relational', 'High',
 'Eliminate repeating groups, partial dependencies, transitive dependencies, and non-trivial candidate key violations.', TRUE),
((SELECT subject_id FROM subjects WHERE slug = 'full-stack'),
 'HTTP Methods and Idempotency', 'REST APIs', 'Medium',
 'GET, PUT, and DELETE are idempotent; POST is not idempotent.', FALSE);
