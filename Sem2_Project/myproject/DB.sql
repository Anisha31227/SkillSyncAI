create database SkillGap;
use SkillGap;
CREATE TABLE User (
user_id INT AUTO_INCREMENT PRIMARY KEY,
full_name VARCHAR(100),
email VARCHAR(100) UNIQUE,
password_hash VARCHAR(255),
education VARCHAR(100),
interest_field VARCHAR(100),
role ENUM('user','admin') DEFAULT 'user',
created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
show tables;
drop database SkillGap;
select *from skillgapanalyzer_user;
select *from skillgapanalyzer_user_skills;
delete from skillgapanalyzer_user where id=1;
  use SkillGap;
  drop table skillgapanalyzer_learning_roadmap;