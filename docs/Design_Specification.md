# ITU Compass · Design Specification

ISE304 Software Engineering · ITU Compass Group · 28 December 2026 · v1.0

Change log · Initial implementation review against Requirements Specification v1.0. Team responsibilities appear in the [project roster](../README.md).

## 1. Introduction

Students enter their own records, consult cited material, compare course plans and explore faculty profiles. Administrators curate academic data. No integration signs students into university systems. A recommendation conveys no offer of supervision.

## 2. System architecture

The browser holds a session token. FastAPI owns authorization, input validation and all data access. Only the assistant and indexing paths use external model services. [Deployment](Deployment.md) documents runtime configuration.

### 2.1 Runtime

```mermaid
flowchart LR
Browser[Next.js browser] -->|HTTPS JSON or multipart| API[FastAPI]
API --> DB[(PostgreSQL)]
API --> PDFs[(PDF storage)]
API -->|texts| E[Embedding endpoint or local vectorizer]
API -->|bounded context| M[Chat service]
```

### 2.2 Packages

The package numbers match the component references in the unit suite. The API is the boundary between browser state and server records.

```mermaid
flowchart TD
UI[CMP-01 Browser] --> API[CMP-02 API]
API --> Auth[CMP-03 Access]
API --> Profile[CMP-04 Profile]
API --> Chat[CMP-06 Assistant]
Chat --> KB[CMP-05 Knowledge base]
API --> Rules[CMP-07 Rules]
API --> Match[CMP-08 Matching]
API --> Home[CMP-09 Dashboard]
Home --> Rules
API --> Admin[CMP-11 Administration]
Admin --> KB
Admin --> Rules
Admin --> Match
API --> Store[CMP-10 Persistence]
```

## 3. Low-level design

### 3.1 Component class views

Arrows show dependencies. UI and API views use the types crossing their boundary. The database definitions are in [migration 001](../backend/migrations/001_initial.sql) and [migration 002](../backend/migrations/002_plus_grades.sql).

#### CMP-01 · Browser

The session retains identity, role and expiry information.

```mermaid
classDiagram
class TokenResponse {
  +access_token
  +token_type
  +expires_in
  +user
}
class UserOut {
  +user_id
  +email
  +display_name
  +role
}
TokenResponse ..> UserOut
```

#### CMP-02 · API

Request validation precedes persistence. Responses contain only permitted fields.

```mermaid
classDiagram
class ProfileUpdate {
  +department_id
  +entry_year
  +class_level
  +research_interests
}
class ProfileOut {
  +display_name
  +email
  +department
  +entry_year
  +class_level
  +research_interests
  +curriculum
  +is_complete
  +notice
}
ProfileUpdate ..> ProfileOut
```

#### CMP-03 · Access

Login checks the stored hash and active flag. Logout increments token version.

```mermaid
classDiagram
class LoginRequest {
  +email
  +password
}
class User {
  +user_id
  +email
  +password_hash
  +display_name
  +role
  +is_active
  +token_version
  +created_at
  +profile
}
class TokenResponse {
  +access_token
  +token_type
  +expires_in
  +user
}
LoginRequest ..> User
LoginRequest ..> TokenResponse
```

#### CMP-04 · Profile

Records are tied to a single student and curriculum. The latest attempt controls credit.

```mermaid
classDiagram
class StudentProfile {
  +profile_id
  +user_id
  +department_id
  +curriculum_version_id
  +entry_year
  +class_level
  +research_interests
  +user
  +department
  +curriculum_version
}
class CompletedCourse {
  +record_id
  +profile_id
  +course_id
  +semester
  +letter_grade
  +course
  +profile
}
class Course {
  +course_id
  +curriculum_version_id
  +course_code
  +name
  +credits
  +category
  +semester
  +curriculum_version
}
StudentProfile ..> CompletedCourse
StudentProfile ..> Course
```

#### CMP-05 · Knowledge base

Chunks retain PDF page provenance. Scope limits department access.

```mermaid
classDiagram
class SourceDocument {
  +document_id
  +title
  +document_type
  +version
  +publication_date
  +official_url
  +entry_year_from
  +entry_year_to
  +applicability_scope
  +storage_path
  +status
  +failure_reason
  +uploaded_by
  +uploaded_at
  +departments
  +chunks
}
class DocumentChunk {
  +chunk_id
  +document_id
  +page_number
  +chunk_index
  +content
  +embedding
  +document
}
class DocumentDepartment {
  +document_id
  +department_id
  +department
}
SourceDocument ..> DocumentChunk
SourceDocument ..> DocumentDepartment
```

#### CMP-06 · Assistant

Only the conversation owner can continue it. Citations belong to the answer.

```mermaid
classDiagram
class Question {
  +question
  +conversation_id
}
class Conversation {
  +conversation_id
  +user_id
  +title
  +created_at
  +last_activity
  +messages
}
class Message {
  +message_id
  +conversation_id
  +sender
  +content
  +evidence_status
  +citations
  +created_at
  +conversation
  +citation_rows
}
class Citation {
  +citation_id
  +message_id
  +document_id
  +page_number
  +citation_number
  +message
}
Question ..> Conversation
Question ..> Message
Question ..> Citation
```

#### CMP-07 · Rules

A directed graph checks prerequisite edges. Temporary grade maps keep scenarios isolated.

```mermaid
classDiagram
class CurriculumVersion {
  +curriculum_version_id
  +department_id
  +entry_year_from
  +entry_year_to
  +is_validated
  +department
}
class Course {
  +course_id
  +curriculum_version_id
  +course_code
  +name
  +credits
  +category
  +semester
  +curriculum_version
}
class PrerequisiteRule {
  +rule_id
  +course_id
  +required_course_id
  +min_grade
  +course
  +required_course
}
class GraduationRequirement {
  +requirement_id
  +curriculum_version_id
  +requirement_type
  +category
  +required_credits
  +required_count
  +course_id
  +description
  +course
}
CurriculumVersion ..> Course
CurriculumVersion ..> PrerequisiteRule
CurriculumVersion ..> GraduationRequirement
```

#### CMP-08 · Matching

Shared terms rank profiles. The response includes matched terms and public work.

```mermaid
classDiagram
class MatchRequest {
  +query
}
class FacultyProfile {
  +faculty_id
  +name
  +title
  +department_id
  +research_areas
  +publications
  +official_url
  +last_verified_at
  +department
}
MatchRequest ..> FacultyProfile
```

#### CMP-09 · Dashboard

Private bookmarks and public unexpired events are fetched separately.

```mermaid
classDiagram
class User {
  +user_id
  +email
  +password_hash
  +display_name
  +role
  +is_active
  +token_version
  +created_at
  +profile
}
class SavedItem {
  +saved_item_id
  +user_id
  +item_type
  +title
  +data
  +created_at
}
class AcademicEvent {
  +event_id
  +title
  +start_date
  +end_date
  +source_document_id
  +link
}
User ..> SavedItem
User ..> AcademicEvent
```

#### CMP-10 · Persistence

The session resolves curriculum versions by department and year.

```mermaid
classDiagram
class Department {
  +department_id
  +code
  +name
}
class CurriculumVersion {
  +curriculum_version_id
  +department_id
  +entry_year_from
  +entry_year_to
  +is_validated
  +department
}
class StudentProfile {
  +profile_id
  +user_id
  +department_id
  +curriculum_version_id
  +entry_year
  +class_level
  +research_interests
  +user
  +department
  +curriculum_version
}
Department ..> CurriculumVersion
Department ..> StudentProfile
```

#### CMP-11 · Administration

Administrator-only writes validate the entity before committing changes.

```mermaid
classDiagram
class EventIn {
  +title
  +start_date
  +end_date
  +link
}
class AcademicEvent {
  +event_id
  +title
  +start_date
  +end_date
  +source_document_id
  +link
}
class FacultyProfile {
  +faculty_id
  +name
  +title
  +department_id
  +research_areas
  +publications
  +official_url
  +last_verified_at
  +department
}
EventIn ..> AcademicEvent
EventIn ..> FacultyProfile
```

### 3.2 Use cases

|Use case|Requirements|Plan tasks|
|---|---|---|
|UC-01 Register|FR-01|T-02|
|UC-02 Login|FR-02, FR-03|T-02, T-03|
|UC-03 Profile|FR-04, FR-05|T-04|
|UC-04 Ask|FR-08, FR-09, FR-10, FR-11, FR-22|T-06, T-07|
|UC-05 History|FR-11|T-07|
|UC-06 Guidance|FR-12, FR-13, FR-18|T-08, T-09|
|UC-07 What-if|FR-14, FR-18|T-09|
|UC-08 Graduation|FR-15|T-10|
|UC-09 Matching|FR-16, FR-17|T-11, T-12|
|UC-10 Dashboard|FR-18, FR-21|T-13, T-15|
|UC-11 Documents|FR-06, FR-07|T-05, T-14|
|UC-12 Maintain data|FR-19, FR-20, FR-21|T-08, T-10, T-11, T-13, T-14|

#### UC-01 · Register

```mermaid
sequenceDiagram
actor Visitor
Visitor->>Web: Register
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Create Student
Service-->>API: Result
else Alternative
Service-->>API: Reject duplicate email or invalid fields
end
API-->>Web: Render result or guidance
```

#### UC-02 · Login

```mermaid
sequenceDiagram
actor Visitor
Visitor->>Web: Login
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Verify active account and issue JWT
Service-->>API: Result
else Alternative
Service-->>API: Return a generic login error
end
API-->>Web: Render result or guidance
```

#### UC-03 · Profile

```mermaid
sequenceDiagram
actor Student
Student->>Web: Profile
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Resolve curriculum and record attempts
Service-->>API: Result
else Alternative
Service-->>API: Ask for retake confirmation
end
API-->>Web: Render result or guidance
```

#### UC-04 · Ask

```mermaid
sequenceDiagram
actor Student
Student->>Web: Ask
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Retrieve scoped passages and validate citations
Service-->>API: Result
else Alternative
Service-->>API: Return insufficient evidence or service notice
end
API-->>Web: Render result or guidance
```

#### UC-05 · History

```mermaid
sequenceDiagram
actor Student
Student->>Web: History
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Load owned messages and recent context
Service-->>API: Result
else Alternative
Service-->>API: Hide inaccessible conversations
end
API-->>Web: Render result or guidance
```

#### UC-06 · Guidance

```mermaid
sequenceDiagram
actor Student
Student->>Web: Guidance
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Compare latest grades against graph edges
Service-->>API: Result
else Alternative
Service-->>API: Explain missing prerequisites or unsupported year
end
API-->>Web: Render result or guidance
```

#### UC-07 · What-if

```mermaid
sequenceDiagram
actor Student
Student->>Web: What-if
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Evaluate a copied grade map and show deltas
Service-->>API: Result
else Alternative
Service-->>API: Reject invalid changes without mutating profile
end
API-->>Web: Render result or guidance
```

#### UC-08 · Graduation

The SBL tracker separates the 62-credit ITU plan from the 64-credit Binghamton outline. It caps elective credit at the group target and estimates GPA from recorded, graded ITU courses. Transition checks use DD in Programming I, Discrete Mathematics and Calculus II with GPA 1.90, then DC in Operating Systems and Algorithms. Graduation requires ITU GPA 2.00 and separate verification of internships and both institutions’ requirements. A course appearing on a class list earns no automatic credit.

```mermaid
sequenceDiagram
actor Student
Student->>Web: Graduation
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Calculate credits and remaining groups
Service-->>API: Result
else Alternative
Service-->>API: Withhold percentage when requirements are missing
end
API-->>Web: Render result or guidance
```

#### UC-09 · Matching

```mermaid
sequenceDiagram
actor Student
Student->>Web: Matching
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Rank shared terms and return advisory cards
Service-->>API: Result
else Alternative
Service-->>API: Suggest different keywords
end
API-->>Web: Render result or guidance
```

#### UC-10 · Dashboard

```mermaid
sequenceDiagram
actor Student
Student->>Web: Dashboard
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Load progress, events, bookmarks and history
Service-->>API: Result
else Alternative
Service-->>API: Isolate failed widget and offer retry
end
API-->>Web: Render result or guidance
```

#### UC-11 · Documents

```mermaid
sequenceDiagram
actor Administrator
Administrator->>Web: Documents
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Validate PDF, index pages and activate version
Service-->>API: Result
else Alternative
Service-->>API: Mark failed processing and preserve previous version
end
API-->>Web: Render result or guidance
```

#### UC-12 · Maintain data

```mermaid
sequenceDiagram
actor Administrator
Administrator->>Web: Maintain data
Web->>API: Submit request
API->>Service: Validate input and access
alt Accepted
Service->>Service: Validate curriculum, faculty or event and save
Service-->>API: Result
else Alternative
Service-->>API: Reject invalid graph, source or dates
end
API-->>Web: Render result or guidance
```

### 3.3 Data flow

Level 0 identifies actors, level 1 separates academic data from student state, and level 2 expands UC-04. The implementation adds explicit service-error and evidence gates to the analysis model.

```mermaid
flowchart LR
Student -->|profile and questions| Compass
Admin -->|approved data| Compass
Compass -->|decision support| Student
Compass -->|validation| Admin
```

```mermaid
flowchart LR
Admin --> Index --> Sources[(Academic sources)]
Student --> Profile --> Records[(Personal records)]
Records --> Rules --> Dashboard
Sources --> Assistant --> Dashboard
Sources --> Matching --> Dashboard
```

```mermaid
flowchart LR
Question --> Scope{Complete profile?}
Scope -->|No| Prompt
Scope -->|Yes| Search
Sources[(Applicable chunks)] --> Search
Search -->|No evidence| Refusal
Search -->|Evidence| Model
Model -->|Failure| Links
Model -->|Success| Verify{Valid references?}
Verify -->|Yes| Answer
Verify -->|No| Refusal
Answer --> History[(Conversation)]
Links --> History
Refusal --> History
```
