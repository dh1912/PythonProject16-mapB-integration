-- Separate content namespace: never overwrite A content or player identifiers.
CREATE TABLE IF NOT EXISTS map_b_id_mapping (
 entity TEXT NOT NULL, source_id INTEGER NOT NULL, runtime_id INTEGER NOT NULL,
 PRIMARY KEY(entity, source_id), UNIQUE(entity, runtime_id));
CREATE TABLE IF NOT EXISTS map_b_locations (
 location_id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL UNIQUE,
 name TEXT NOT NULL, x REAL NOT NULL, y REAL NOT NULL, description TEXT);
CREATE TABLE IF NOT EXISTS map_b_events (
 event_id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL UNIQUE,
 location_id INTEGER NOT NULL REFERENCES map_b_locations(location_id),
 quest_id INTEGER NOT NULL UNIQUE, quest_key TEXT NOT NULL UNIQUE,
 title TEXT NOT NULL, year INTEGER NOT NULL, date TEXT NOT NULL,
 summary TEXT NOT NULL, citation TEXT NOT NULL, npc_json TEXT NOT NULL,
 legacy_timeline TEXT);
CREATE TABLE IF NOT EXISTS map_b_evidence (
 clue_id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL UNIQUE,
 event_id INTEGER NOT NULL REFERENCES map_b_events(event_id),
 title TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS map_b_questions (
 question_id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL UNIQUE,
 event_id INTEGER NOT NULL REFERENCES map_b_events(event_id),
 text TEXT NOT NULL, options_json TEXT NOT NULL,
 answer INTEGER NOT NULL CHECK(answer BETWEEN 0 AND 3), explanation TEXT NOT NULL);