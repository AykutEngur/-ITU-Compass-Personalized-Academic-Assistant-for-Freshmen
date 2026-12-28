CREATE TABLE departments (
	department_id SERIAL NOT NULL,
	code VARCHAR(10) NOT NULL,
	name VARCHAR(150) NOT NULL,
	PRIMARY KEY (department_id),
	UNIQUE (code)
);

CREATE TABLE users (
	user_id SERIAL NOT NULL,
	email VARCHAR(255) NOT NULL,
	password_hash VARCHAR(255) NOT NULL,
	display_name VARCHAR(100) NOT NULL,
	role VARCHAR(20) NOT NULL,
	is_active BOOLEAN NOT NULL,
	token_version INTEGER NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (user_id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE conversations (
	conversation_id SERIAL NOT NULL,
	user_id INTEGER NOT NULL,
	title VARCHAR(120) NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	last_activity TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (conversation_id),
	FOREIGN KEY(user_id) REFERENCES users (user_id)
);

CREATE INDEX ix_conversations_user_id ON conversations (user_id);

CREATE TABLE curriculum_versions (
	curriculum_version_id SERIAL NOT NULL,
	department_id INTEGER NOT NULL,
	entry_year_from INTEGER NOT NULL,
	entry_year_to INTEGER,
	is_validated BOOLEAN NOT NULL,
	PRIMARY KEY (curriculum_version_id),
	FOREIGN KEY(department_id) REFERENCES departments (department_id)
);

CREATE TABLE faculty_profiles (
	faculty_id SERIAL NOT NULL,
	name VARCHAR(150) NOT NULL,
	title VARCHAR(50) NOT NULL,
	department_id INTEGER NOT NULL,
	research_areas TEXT NOT NULL,
	publications TEXT NOT NULL,
	official_url VARCHAR(500) NOT NULL,
	last_verified_at DATE NOT NULL,
	PRIMARY KEY (faculty_id),
	FOREIGN KEY(department_id) REFERENCES departments (department_id)
);

CREATE TABLE saved_items (
	saved_item_id SERIAL NOT NULL,
	user_id INTEGER NOT NULL,
	item_type VARCHAR(20) NOT NULL,
	title VARCHAR(200) NOT NULL,
	data TEXT NOT NULL,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (saved_item_id),
	FOREIGN KEY(user_id) REFERENCES users (user_id)
);

CREATE INDEX ix_saved_items_user_id ON saved_items (user_id);

CREATE TABLE source_documents (
	document_id SERIAL NOT NULL,
	title VARCHAR(255) NOT NULL,
	document_type VARCHAR(30) NOT NULL,
	version VARCHAR(50) NOT NULL,
	publication_date DATE NOT NULL,
	official_url VARCHAR(500) NOT NULL,
	entry_year_from INTEGER,
	entry_year_to INTEGER,
	applicability_scope VARCHAR(20) NOT NULL,
	storage_path VARCHAR(500) NOT NULL,
	status VARCHAR(20) NOT NULL,
	failure_reason VARCHAR(500),
	uploaded_by INTEGER NOT NULL,
	uploaded_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (document_id),
	FOREIGN KEY(uploaded_by) REFERENCES users (user_id)
);

CREATE TABLE academic_events (
	event_id SERIAL NOT NULL,
	title VARCHAR(200) NOT NULL,
	start_date DATE NOT NULL,
	end_date DATE NOT NULL,
	source_document_id INTEGER,
	link VARCHAR(500),
	PRIMARY KEY (event_id),
	FOREIGN KEY(source_document_id) REFERENCES source_documents (document_id)
);

CREATE TABLE courses (
	course_id SERIAL NOT NULL,
	curriculum_version_id INTEGER NOT NULL,
	course_code VARCHAR(20) NOT NULL,
	name VARCHAR(200) NOT NULL,
	credits INTEGER NOT NULL,
	category VARCHAR(30) NOT NULL,
	semester INTEGER,
	PRIMARY KEY (course_id),
	UNIQUE (curriculum_version_id, course_code),
	FOREIGN KEY(curriculum_version_id) REFERENCES curriculum_versions (curriculum_version_id)
);

CREATE TABLE document_chunks (
	chunk_id SERIAL NOT NULL,
	document_id INTEGER NOT NULL,
	page_number INTEGER NOT NULL,
	chunk_index INTEGER NOT NULL,
	content TEXT NOT NULL,
	embedding TEXT NOT NULL,
	PRIMARY KEY (chunk_id),
	FOREIGN KEY(document_id) REFERENCES source_documents (document_id)
);

CREATE TABLE document_departments (
	document_id INTEGER NOT NULL,
	department_id INTEGER NOT NULL,
	PRIMARY KEY (document_id, department_id),
	FOREIGN KEY(document_id) REFERENCES source_documents (document_id),
	FOREIGN KEY(department_id) REFERENCES departments (department_id)
);

CREATE TABLE messages (
	message_id SERIAL NOT NULL,
	conversation_id INTEGER NOT NULL,
	sender VARCHAR(20) NOT NULL,
	content TEXT NOT NULL,
	evidence_status VARCHAR(30),
	citations TEXT,
	created_at TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (message_id),
	FOREIGN KEY(conversation_id) REFERENCES conversations (conversation_id)
);

CREATE INDEX ix_messages_conversation_id ON messages (conversation_id);

CREATE TABLE student_profiles (
	profile_id SERIAL NOT NULL,
	user_id INTEGER NOT NULL,
	department_id INTEGER,
	curriculum_version_id INTEGER,
	entry_year INTEGER,
	class_level INTEGER,
	research_interests TEXT,
	PRIMARY KEY (profile_id),
	UNIQUE (user_id),
	FOREIGN KEY(user_id) REFERENCES users (user_id),
	FOREIGN KEY(department_id) REFERENCES departments (department_id),
	FOREIGN KEY(curriculum_version_id) REFERENCES curriculum_versions (curriculum_version_id)
);

CREATE TABLE citations (
	citation_id SERIAL NOT NULL,
	message_id INTEGER NOT NULL,
	document_id INTEGER NOT NULL,
	page_number INTEGER NOT NULL,
	citation_number INTEGER NOT NULL,
	PRIMARY KEY (citation_id),
	FOREIGN KEY(message_id) REFERENCES messages (message_id),
	FOREIGN KEY(document_id) REFERENCES source_documents (document_id)
);

CREATE INDEX ix_citations_message_id ON citations (message_id);

CREATE TABLE completed_courses (
	record_id SERIAL NOT NULL,
	profile_id INTEGER NOT NULL,
	course_id INTEGER NOT NULL,
	semester VARCHAR(20) NOT NULL,
	letter_grade VARCHAR(2) NOT NULL,
	PRIMARY KEY (record_id),
	FOREIGN KEY(profile_id) REFERENCES student_profiles (profile_id),
	FOREIGN KEY(course_id) REFERENCES courses (course_id)
);

CREATE TABLE graduation_requirements (
	requirement_id SERIAL NOT NULL,
	curriculum_version_id INTEGER NOT NULL,
	requirement_type VARCHAR(30) NOT NULL,
	category VARCHAR(30),
	required_credits INTEGER,
	required_count INTEGER,
	course_id INTEGER,
	description VARCHAR(200),
	PRIMARY KEY (requirement_id),
	FOREIGN KEY(curriculum_version_id) REFERENCES curriculum_versions (curriculum_version_id),
	FOREIGN KEY(course_id) REFERENCES courses (course_id)
);

CREATE TABLE prerequisite_rules (
	rule_id SERIAL NOT NULL,
	course_id INTEGER NOT NULL,
	required_course_id INTEGER NOT NULL,
	min_grade VARCHAR(2) NOT NULL,
	PRIMARY KEY (rule_id),
	FOREIGN KEY(course_id) REFERENCES courses (course_id),
	FOREIGN KEY(required_course_id) REFERENCES courses (course_id)
);
