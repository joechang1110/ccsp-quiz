CREATE DATABASE IF NOT EXISTS ccsp_quiz CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ccsp_quiz;

CREATE TABLE IF NOT EXISTS chapters (
  id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(255) NOT NULL,
  UNIQUE KEY uk_title(title)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS questions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  chapter_id INT NOT NULL,
  q_no INT NOT NULL,
  stem TEXT NOT NULL,
  option_a TEXT,
  option_b TEXT,
  option_c TEXT,
  option_d TEXT,
  correct CHAR(1),
  explanation MEDIUMTEXT,
  raw_block MEDIUMTEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uk_ch_qno (chapter_id, q_no),
  CONSTRAINT fk_ch FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
