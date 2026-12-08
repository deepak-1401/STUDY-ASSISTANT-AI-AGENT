CREATE DATABASE IF NOT EXISTS study_assistant
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE study_assistant;

-- ==========================================
-- 1. Existing Core Tables (Preserved)
-- ==========================================
CREATE TABLE IF NOT EXISTS topics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    topic VARCHAR(255) NOT NULL,
    roadmap LONGTEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    concept VARCHAR(255) NOT NULL,
    explanation LONGTEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS quiz_results (
    id INT AUTO_INCREMENT PRIMARY KEY,
    topic VARCHAR(255) NOT NULL,
    score INT NOT NULL,
    total INT NOT NULL,
    percentage DECIMAL(5,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- 2. Student Profile & Subjects (Phase 6 Ready)
-- ==========================================
CREATE TABLE IF NOT EXISTS student_profile (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL DEFAULT 'Student',
    learning_level ENUM('Beginner', 'Intermediate', 'Exam Prep') NOT NULL DEFAULT 'Beginner',
    learning_goals TEXT,
    preferred_style VARCHAR(100) DEFAULT 'Step-by-step with examples',
    daily_study_hours DECIMAL(4,2) DEFAULT 1.00,
    preferred_difficulty ENUM('Easy', 'Medium', 'Hard') DEFAULT 'Medium',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS subjects (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    name VARCHAR(150) NOT NULL,
    exam_date DATE NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_subjects_student
        FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE
);

-- ==========================================
-- 3. Topic Mastery & Granular Quiz Questions
-- ==========================================
CREATE TABLE IF NOT EXISTS topic_mastery (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    subject_id INT NULL,
    topic_name VARCHAR(255) NOT NULL,
    attempts_count INT NOT NULL DEFAULT 0,
    correct_answers INT NOT NULL DEFAULT 0,
    total_questions INT NOT NULL DEFAULT 0,
    mastery_score DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    status ENUM('Weak', 'Improving', 'Good', 'Strong') NOT NULL DEFAULT 'Weak',
    last_practiced TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_student_topic (student_id, topic_name),
    CONSTRAINT fk_mastery_student
        FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_mastery_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(id)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    quiz_result_id INT NOT NULL,
    topic VARCHAR(255) NOT NULL,
    difficulty ENUM('Easy', 'Medium', 'Hard') NOT NULL DEFAULT 'Medium',
    question_text TEXT NOT NULL,
    option_a VARCHAR(500) NOT NULL,
    option_b VARCHAR(500) NOT NULL,
    option_c VARCHAR(500) NOT NULL,
    option_d VARCHAR(500) NOT NULL,
    correct_answer CHAR(1) NOT NULL,
    user_answer CHAR(1) NULL,
    is_correct BOOLEAN NOT NULL DEFAULT FALSE,
    explanation TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_quiz_questions_result
        FOREIGN KEY (quiz_result_id) REFERENCES quiz_results(id)
        ON DELETE CASCADE
);

-- ==========================================
-- 4. Dynamic Study Plans & Tasks (Phase 9 Ready)
-- ==========================================
CREATE TABLE IF NOT EXISTS study_plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    subject_id INT NULL,
    title VARCHAR(255) NOT NULL,
    duration_days INT NOT NULL DEFAULT 7,
    status ENUM('Active', 'Completed', 'Archived') NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_plans_student
        FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_plans_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(id)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS study_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    plan_id INT NOT NULL,
    topic_name VARCHAR(255) NOT NULL,
    scheduled_date DATE NOT NULL,
    estimated_minutes INT NOT NULL DEFAULT 60,
    task_type ENUM('Learn', 'Practice', 'Quiz', 'Revision') NOT NULL DEFAULT 'Learn',
    is_completed BOOLEAN NOT NULL DEFAULT FALSE,
    completed_at TIMESTAMP NULL,
    CONSTRAINT fk_tasks_plan
        FOREIGN KEY (plan_id) REFERENCES study_plans(id)
        ON DELETE CASCADE
);

-- ==========================================
-- 5. Offline RAG Documents & Agent Runs (Phases 7 & 8)
-- ==========================================
CREATE TABLE IF NOT EXISTS documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    subject_id INT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    page_count INT NOT NULL DEFAULT 0,
    chunk_count INT NOT NULL DEFAULT 0,
    collection_name VARCHAR(150) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_docs_student
        FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_docs_subject
        FOREIGN KEY (subject_id) REFERENCES subjects(id)
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS agent_runs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    user_request TEXT NOT NULL,
    selected_action VARCHAR(150),
    tool_name VARCHAR(150),
    tool_input TEXT,
    tool_output_summary TEXT,
    status ENUM('Success', 'Failed', 'Stopped') NOT NULL DEFAULT 'Success',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_agent_student
        FOREIGN KEY (student_id) REFERENCES student_profile(id)
        ON DELETE CASCADE
);