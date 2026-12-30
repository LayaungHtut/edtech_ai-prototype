-- Empty database only. Alembic revisions 001 through 003.
BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE users (
    id SERIAL NOT NULL, 
    email VARCHAR NOT NULL, 
    password VARCHAR NOT NULL, 
    role VARCHAR NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (email)
);

CREATE TABLE classrooms (
    id SERIAL NOT NULL, 
    owner INTEGER NOT NULL, 
    name VARCHAR NOT NULL, 
    code VARCHAR, 
    rules JSON NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(owner) REFERENCES users (id), 
    UNIQUE (code)
);

CREATE INDEX ix_classrooms_owner ON classrooms (owner);

CREATE TABLE memberships (
    id SERIAL NOT NULL, 
    room INTEGER NOT NULL, 
    student INTEGER NOT NULL, 
    rules JSON NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (room, student), 
    FOREIGN KEY(room) REFERENCES classrooms (id), 
    FOREIGN KEY(student) REFERENCES users (id)
);

CREATE INDEX ix_memberships_room ON memberships (room);

CREATE INDEX ix_memberships_student ON memberships (student);

CREATE TABLE curricula (
    id SERIAL NOT NULL, 
    room INTEGER NOT NULL, 
    name VARCHAR NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(room) REFERENCES classrooms (id)
);

CREATE INDEX ix_curricula_room ON curricula (room);

CREATE TABLE concepts (
    id SERIAL NOT NULL, 
    course INTEGER NOT NULL, 
    name VARCHAR NOT NULL, 
    parent INTEGER, 
    lessons JSON NOT NULL, 
    difficulty INTEGER NOT NULL, 
    active INTEGER NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(course) REFERENCES curricula (id), 
    FOREIGN KEY(parent) REFERENCES concepts (id)
);

CREATE INDEX ix_concepts_course ON concepts (course);

CREATE TABLE prerequisites (
    id SERIAL NOT NULL, 
    topic INTEGER NOT NULL, 
    requires INTEGER NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (topic, requires), 
    FOREIGN KEY(topic) REFERENCES concepts (id), 
    FOREIGN KEY(requires) REFERENCES concepts (id)
);

CREATE INDEX ix_prerequisites_requires ON prerequisites (requires);

CREATE INDEX ix_prerequisites_topic ON prerequisites (topic);

INSERT INTO alembic_version(version_num) VALUES ('001');

CREATE TABLE questions (
    id SERIAL NOT NULL, 
    topic INTEGER NOT NULL, 
    prompt VARCHAR NOT NULL, 
    options JSON NOT NULL, 
    answer INTEGER NOT NULL, 
    reasons JSON NOT NULL, 
    hints JSON NOT NULL, 
    mode VARCHAR NOT NULL, 
    family VARCHAR NOT NULL, 
    target INTEGER, 
    PRIMARY KEY (id), 
    UNIQUE (topic, prompt), 
    FOREIGN KEY(topic) REFERENCES concepts (id), 
    FOREIGN KEY(target) REFERENCES memberships (id)
);

CREATE INDEX ix_questions_target ON questions (target);

CREATE INDEX ix_questions_topic ON questions (topic);

CREATE TABLE attempts (
    id SERIAL NOT NULL, 
    member INTEGER NOT NULL, 
    item INTEGER NOT NULL, 
    topic INTEGER NOT NULL, 
    started INTEGER NOT NULL, 
    deadline INTEGER NOT NULL, 
    finished INTEGER, 
    choice INTEGER, 
    confidence VARCHAR, 
    result VARCHAR, 
    reason VARCHAR, 
    level INTEGER, 
    PRIMARY KEY (id), 
    UNIQUE (member, item), 
    FOREIGN KEY(member) REFERENCES memberships (id), 
    FOREIGN KEY(item) REFERENCES questions (id), 
    FOREIGN KEY(topic) REFERENCES concepts (id)
);

CREATE INDEX ix_attempts_item ON attempts (item);

CREATE INDEX ix_attempts_member ON attempts (member);

CREATE INDEX ix_attempts_topic ON attempts (topic);

CREATE TABLE hint_interactions (
    id SERIAL NOT NULL, 
    attempt INTEGER NOT NULL, 
    level INTEGER NOT NULL, 
    requested INTEGER NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(attempt) REFERENCES attempts (id)
);

CREATE INDEX ix_hint_interactions_attempt ON hint_interactions (attempt);

CREATE TABLE media_assets (
    id SERIAL NOT NULL, 
    topic INTEGER NOT NULL, 
    public_id VARCHAR NOT NULL, 
    url VARCHAR NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(topic) REFERENCES concepts (id)
);

CREATE INDEX ix_media_assets_topic ON media_assets (topic);

UPDATE alembic_version SET version_num='002' WHERE version_num='001';

CREATE TABLE user_profiles (
    user_id INTEGER NOT NULL,
    display_name VARCHAR(60) DEFAULT '' NOT NULL,
    avatar VARCHAR(16) DEFAULT 'indigo' NOT NULL,
    session_version INTEGER DEFAULT '0' NOT NULL,
    PRIMARY KEY (user_id),
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

UPDATE alembic_version SET version_num='003' WHERE version_num='002';

COMMIT;


SELECT version_num FROM alembic_version;
SELECT tablename FROM pg_tables WHERE schemaname=current_schema() ORDER BY tablename;
