-- Run this in Neon Console -> SQL Editor
-- Creates the source table (20 unstructured rows) and target table (5 migrated rows)

CREATE TABLE IF NOT EXISTS raw_notes (
    id SERIAL PRIMARY KEY,
    raw_text TEXT NOT NULL,
    source_system VARCHAR(50),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS migrated_notes (
    note_id INT PRIMARY KEY,
    clean_text TEXT NOT NULL,
    category VARCHAR(30) NOT NULL,
    priority INT NOT NULL CHECK (priority IN (1, 2)),
    owner VARCHAR(50) NOT NULL,
    due_date DATE NOT NULL,
    tags TEXT[] NOT NULL DEFAULT '{}',
    word_count INT NOT NULL CHECK (word_count > 0),
    migrated_at TIMESTAMP DEFAULT NOW()
);

-- Clear previous test data if re-running
TRUNCATE TABLE raw_notes RESTART IDENTITY;
TRUNCATE TABLE migrated_notes;

-- Insert 20 unstructured notes (5 are [P1]/[P2] actionable rows needed for migration; 15 are noise/routine)
INSERT INTO raw_notes (raw_text, source_system) VALUES
('  [P1] URGENT: Payment gateway returning 502 in prod! owner=@alice due=2026-12-01 #ops #payments  ', 'pagerduty'),
(' [P1] CRITICAL: Neon replica lag exceeded 30s on checkout DB. owner=@bob due=2026-12-01 #ops #database ', 'slack'),
('[P2] ACTION REQUIRED: Enterprise client Acme Corp invoice #8841 overdue by 14 days! owner=@carol due=2026-12-03 #finance', 'email'),
('  [P2] HIGH: S3 bucket policy audit needed before SOC2 review. owner=@dave due=2026-12-05 #security  ', 'jira'),
('[P2] ACTION REQUIRED: Customer refund escalation #3092 waiting approval. owner=@eve due=2026-12-02 #support', 'zendesk'),
('fyi team lunch moved to 1pm on friday #general', 'slack'),
('test note 123 ignore please', 'web'),
('  reminder: update onboarding slides next month #docs  ', 'notion'),
('spam: win a free gift card click here', 'email'),
('coffee machine on 3rd floor is fixed now #office', 'slack'),
('low priority: clean up old dev branches when free #eng', 'github'),
('weekly standup notes: everyone on track #meetings', 'notion'),
('   testing webhook payload... disregard   ', 'webhook'),
('newsletter draft looks good to send next week #marketing', 'email'),
('low: rename staging bucket readme typo #docs', 'github'),
('happy birthday to @frank! cake in kitchen #social', 'slack'),
('archive: q1 metrics spreadsheet link saved in drive #analytics', 'drive'),
('draft idea: maybe add dark mode in v3 #product', 'web'),
('ping: checking if slack bot is online', 'slack'),
('resolved last week: minor css alignment on footer #ui', 'jira');

-- Verify 20 rows were inserted
SELECT COUNT(*) AS total_raw_rows FROM raw_notes;
