BEGIN TRANSACTION;
CREATE TABLE IF NOT EXISTS "assessment_bank" (
	"assessment_id"	INTEGER,
	"assessment_name"	TEXT NOT NULL,
	"description"	TEXT,
	"status"	TEXT,
	"available_until"	TEXT,
	"type"	TEXT,
	"subject"	TEXT,
	PRIMARY KEY("assessment_id" AUTOINCREMENT)
);
CREATE TABLE IF NOT EXISTS "assessment_scores" (
	"id"	INTEGER,
	"assessment_id"	INTEGER NOT NULL,
	"student_no"	TEXT NOT NULL,
	"score"	INTEGER NOT NULL,
	"total"	INTEGER NOT NULL,
	"is_submitted"	INTEGER DEFAULT 1,
	"submitted_at"	DATETIME DEFAULT CURRENT_TIMESTAMP,
	PRIMARY KEY("id" AUTOINCREMENT),
	FOREIGN KEY("assessment_id") REFERENCES "assessments"("id") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "assessments" (
	"id"	INTEGER,
	"title"	TEXT NOT NULL,
	"subject"	TEXT NOT NULL,
	"type"	TEXT NOT NULL,
	"available_until"	TEXT NOT NULL,
	"status"	TEXT NOT NULL,
	"quiz_id"	INTEGER,
	"description"	TEXT,
	PRIMARY KEY("id" AUTOINCREMENT)
);
CREATE TABLE IF NOT EXISTS "attendance" (
	"id"	INTEGER,
	"student_id"	TEXT NOT NULL,
	"attendance_date"	TEXT NOT NULL,
	"status"	TEXT NOT NULL,
	"remarks"	TEXT,
	PRIMARY KEY("id" AUTOINCREMENT),
	UNIQUE("student_id","attendance_date")
);
CREATE TABLE IF NOT EXISTS "grade_records" (
	"id"	INTEGER,
	"student_no"	REAL NOT NULL,
	"student_name"	BLOB NOT NULL,
	"prelim"	REAL,
	"midterm"	NUMERIC,
	"final"	REAL,
	"equivalent_grade"	REAL,
	"remarks"	TEXT,
	"prelim_quiz1_score"	REAL,
	"prelim_quiz1_total"	REAL,
	"prelim_quiz1_equivalent"	REAL,
	"prelim_quiz1_remarks"	TEXT,
	"prelim_quiz2_score"	REAL,
	"prelim_quiz2_total"	REAL,
	"prelim_quiz2_equivalent"	REAL,
	"prelim_quiz2_remarks"	TEXT,
	"prelim_quiz3_score"	REAL,
	"prelim_quiz3_total"	REAL,
	"prelim_quiz3_equivalent"	REAL,
	"prelim_quiz3_remarks"	REAL,
	"prelim_exam_score"	REAL,
	"prelim_exam_total"	REAL,
	"prelim_exam_equivalent"	REAL,
	"prelim_exam_remarks"	TEXT,
	"midterm_quiz1_score"	REAL,
	"midterm_quiz1_total"	REAL,
	"midterm_quiz1_equivalent"	REAL,
	"midterm_quiz1_remarks"	TEXT,
	"midterm_quiz2_score"	REAL,
	"midterm_quiz2_total"	REAL,
	"midterm_quiz2_equivalent"	REAL,
	"midterm_quiz2_remarks"	TEXT,
	"midterm_quiz3_score"	REAL,
	"midterm_quiz3_total"	REAL,
	"midterm_quiz3_equivalent"	REAL,
	"midterm_quiz3_remarks"	TEXT,
	"final_quiz1_score"	REAL,
	"final_quiz1_total"	REAL,
	"final_quiz1_equivalent"	REAL,
	"final_quiz1_remarks"	TEXT,
	"final_quiz2_score"	REAL,
	"final_quiz2_total"	REAL,
	"final_quiz2_equivalent"	REAL,
	"final_quiz2_remarks"	TEXT,
	"final_quiz3_score"	REAL,
	"final_quiz3_total"	REAL,
	"final_quiz3_equivalent"	REAL,
	"final_quiz3_remarks"	TEXT,
	"overall_remarks"	TEXT,
	"timestamp"	DATETIME DEFAULT CURRENT_TIMESTAMP,
	"midterm_exam_score"	REAL,
	"midterm_exam_total"	REAL,
	"midterm_exam_equivalent"	REAL,
	"midterm_exam_remarks"	TEXT,
	"final_exam_score"	REAL,
	"final_exam_total"	REAL,
	"final_exam_equivalent"	REAL,
	"final_exam_remarks"	TEXT,
	PRIMARY KEY("id" AUTOINCREMENT)
);
CREATE TABLE IF NOT EXISTS "question_bank" (
	"question_id"	INTEGER,
	"question"	TEXT NOT NULL,
	"choice1"	TEXT,
	"choice2"	TEXT,
	"choice3"	TEXT,
	"choice4"	TEXT,
	"correct_answer"	TEXT NOT NULL,
	"type"	TEXT NOT NULL CHECK("type" IN ('mcq', 'short')),
	"assessment_id"	INTEGER,
	PRIMARY KEY("question_id" AUTOINCREMENT),
	FOREIGN KEY("assessment_id") REFERENCES "assessments"("id") ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS "registration" (
	"student_no"	varchar(10),
	"access"	varchar(20),
	"Name"	varchar(100) NOT NULL,
	"LastName"	varchar(100) NOT NULL,
	"Password"	varchar(16),
	"Course"	varchar(100),
	"Section"	varchar(100),
	"yr_lvl"	varchar(100),
	"auth_key"	VARCHAR(100),
	"approval_status"	TEXT DEFAULT 'Pending',
	PRIMARY KEY("student_no")
);
CREATE TABLE IF NOT EXISTS "student_answers" (
	"id"	INTEGER,
	"assessment_id"	INTEGER,
	"student_no"	TEXT,
	"question_id"	INTEGER,
	"answer"	TEXT,
	"manual_status"	TEXT,
	PRIMARY KEY("id" AUTOINCREMENT),
	FOREIGN KEY("assessment_id") REFERENCES "assessments"("id") ON DELETE CASCADE,
	FOREIGN KEY("question_id") REFERENCES "question_bank"("question_id") ON DELETE CASCADE,
	FOREIGN KEY("student_no") REFERENCES "registration"("student_no") ON DELETE CASCADE
);
INSERT INTO "assessment_bank" VALUES (142,'Final Exam','','Published','2025-05-30','Departmental','Math');
INSERT INTO "assessment_bank" VALUES (145,'Prelim Term',NULL,'Published','2025-05-30',NULL,NULL);
INSERT INTO "assessment_scores" VALUES (22,145,'M2025-00001',5,5,1,'2025-05-12 13:21:50');
INSERT INTO "assessments" VALUES (145,'Prelim Term','Science','Prelim','2025-05-30','Published',NULL,NULL);
INSERT INTO "attendance" VALUES (1,'M2023-00005','2025-04-18','present','');
INSERT INTO "attendance" VALUES (2,'M2023-0000','2025-04-18','present','');
INSERT INTO "attendance" VALUES (3,'M2003-01','2025-04-03','present','');
INSERT INTO "attendance" VALUES (4,'M2014-00001','2025-04-19','present','');
INSERT INTO "attendance" VALUES (5,'M2014-00001','2025-04-18','present','');
INSERT INTO "attendance" VALUES (6,'M2020-00001','2025-04-21','present','');
INSERT INTO "attendance" VALUES (7,'M2023-0000','2025-04-21','present','');
INSERT INTO "attendance" VALUES (8,'M2025-00001','2025-04-28','present','');
INSERT INTO "attendance" VALUES (9,'M2025-00001','2025-05-02','present','');
INSERT INTO "attendance" VALUES (10,'M2025-00001','2025-05-05','present','');
INSERT INTO "attendance" VALUES (11,'M2025-00001','2025-05-08','present','');
INSERT INTO "grade_records" VALUES (15,'M2025-00001','Lawrence Vitor',1.0,1,1.0,1.0,'Passed',100.0,100.0,1.0,'Passed',30.0,30.0,1.0,'Passed',30.0,30.0,1.0,'Passed',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',30.0,30.0,1.0,'Passed',30.0,30.0,1.0,'Passed',100.0,100.0,1.0,'Passed',30.0,30.0,1.0,'Passed',30.0,30.0,1.0,'Passed',NULL,'2025-04-27 18:40:59',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed');
INSERT INTO "grade_records" VALUES (17,'M2025-00006','Zach Martin',2.2,1,NULL,NULL,NULL,25.0,30.0,2.25,'Passed',53.0,60.0,1.75,'Passed',43.0,50.0,2.0,'Passed',32.0,40.0,2.5,'Passed',25.0,25.0,1.0,'Passed',25.0,25.0,1.0,'Passed',25.0,25.0,1.0,'Passed',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'2025-04-28 00:27:18',25.0,25.0,1.0,'Passed',NULL,NULL,NULL,NULL);
INSERT INTO "grade_records" VALUES (18,'M2025-00004','Kurth Anonical',1.0,1,1.0,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,20.0,25.0,2.5,'Passed',20.0,20.0,1.0,'Passed',20.0,20.0,1.0,'Passed',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'2025-04-28 05:03:59',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO "grade_records" VALUES (19,'M2025-00002','Clarise Lapinig',1.0,1,1.0,NULL,NULL,100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'2025-04-28 08:50:18',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed');
INSERT INTO "grade_records" VALUES (20,'M2025-00005','George Reyes',2.0,2.33,1.0,1.699,'Passed',100.0,100.0,1.0,'Passed',50.0,100.0,5.0,'Failed',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',100.0,100.0,1.0,'Passed',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,100.0,100.0,1.0,'Passed',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'2025-04-29 11:15:58',75.0,100.0,3.0,'Passed',100.0,100.0,1.0,'Passed');
INSERT INTO "grade_records" VALUES (21,'M2025-00007','Lance Banday',5.0,5,5.0,NULL,NULL,100.0,100.0,1.0,'Passed',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,100.0,100.0,1.0,'Passed',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'2025-04-29 11:22:07',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO "grade_records" VALUES (22,'M2025-00003','Hirotaka Saito',2.67,5,5.0,4.301,'Failed',75.0,100.0,3.0,'Passed',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,80.0,100.0,2.5,'Passed',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'2025-05-04 23:45:12',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO "question_bank" VALUES (46,'Hi',NULL,NULL,NULL,NULL,'short','short',142);
INSERT INTO "question_bank" VALUES (47,'What is the capital city of France?',NULL,NULL,NULL,NULL,'short','short',142);
INSERT INTO "question_bank" VALUES (48,'Who wrote the play Romeo and Juliet?',NULL,NULL,NULL,NULL,'short','short',142);
INSERT INTO "question_bank" VALUES (49,'What gas do plants absorb from the atmosphere during photosynthesis?','Oxygen','Carbon Dioxide','Nitrogen','Hydrogen','choice2','mcq',142);
INSERT INTO "question_bank" VALUES (50,'Hello',NULL,NULL,NULL,NULL,'short','short',145);
INSERT INTO "question_bank" VALUES (51,'What is the process by which plants make their own food using sunlight?',NULL,NULL,NULL,NULL,'short','short',145);
INSERT INTO "question_bank" VALUES (52,'Explain the difference between a physical change and a chemical change.',NULL,NULL,NULL,NULL,'short','short',145);
INSERT INTO "question_bank" VALUES (53,'Which of the following is the chemical formula for water?','H2O','CO2','O2','H2O2','choice1','mcq',145);
INSERT INTO "question_bank" VALUES (54,'What is the most abundant gas in Earth''s atmosphere?','Carbon dioxide','Oxygen','Nitrogen','Hydrogen','choice3','mcq',145);
INSERT INTO "registration" VALUES ('M2025-00001','Student','Lawrence','Vitor','scrypt:32768:8:1$y1WrDdwRZgEbXeMd$6a967107cea04ad2fd4385de06e7ccbfce16c10fe392f15466a7c28d3f2c13def96175cb241fa179cd6ec0a7aa138148ed5f81480301871b5660874a3e6e59ac','Bachelor of Science in Computer Engineering','2CpE-A','2nd Year',NULL,'Approved');
INSERT INTO "registration" VALUES ('Admin1','Admin','','','scrypt:32768:8:1$BAu8w2Cx4zrJAp8A$7b47f172a5fa36429313b9a0b97dfc38d4a0c66ec881036acca5c9de3c54a5d12a97743f37ac3e8918101cc46e490f27fcc9535a713a98dbaad7210b33f5a1d5',NULL,NULL,NULL,'URSAUTH2025','Pending');
INSERT INTO "registration" VALUES ('M2025-00005','Student','George','Reyes','scrypt:32768:8:1$RTI9FTN7arEIaYv5$784abf43af7e2fd7b4e4dc83caf923769d09f9197a190327f70659434513508425c36a0416f4aca1ea8e3ed2c63f241144d0408e6a908fe2e262f7400aa6a654','Bachelor of Science in Computer Engineering','3CpE-A','3rd Year',NULL,'Approved');
INSERT INTO "registration" VALUES ('M2025-00002','Student','Clarise','Lapinig','scrypt:32768:8:1$PykHP6ubvYwolylU$bad514b24598f81c4bd2b8633a1682a04defd36d6d73a114fa39b6998aed1eef02901a4b4e9b0e1e882b2a9453808589c61243a22d99f4d4473f17ea507fe454','Bachelor of Science in Computer Engineering','1CpE-A','1st Year',NULL,'Approved');
INSERT INTO "registration" VALUES ('M2025-00003','Student','Hirotaka','Saito','scrypt:32768:8:1$7XfVhT4SPqFOGtmm$cb7c35ac0b3439495a9a5f3cb2ed84b4b330f0d8cc4b4338b1b461deafebf59ffb4ca875900c2a980e3bf8a3f9bf0151757bfec286b76f0e7f42a236b00438ca','Bachelor of Science in Civil Engineering','4CE-A','4th Year',NULL,'Approved');
INSERT INTO "registration" VALUES ('M2025-00004','Student','Kurth','Anonical','scrypt:32768:8:1$jZKiP4lXswFVu68U$8c0cf1dd013d14540d82494aea6b9ca83695c8566e53bae2bde0d8665464b18d097559b6866302de8d74eaa255a6192ec6f4969632a4007b4add9df89dbe8ee2','Bachelor of Science in Mechanical Engineering','2ME-A','2nd Year',NULL,'Approved');
INSERT INTO "registration" VALUES ('M2025-00007','Student','Lance','Banday','scrypt:32768:8:1$idc5u5Z2bXwZPkWI$c85077e2e8818db469a74ef888d3743382ad6dfba5b3715dd9ae4ef218e0ef9cfb0cd8d2f2b13622db6cdcadeb4266b634c9e80a9a0cf1fe97456b9d1bf0579d','Bachelor of Science in Computer Engineering','2CpE-A','2nd Year',NULL,'Approved');
INSERT INTO "registration" VALUES ('M2025-00008','Student','Alden','Simon','scrypt:32768:8:1$KPpMYtO6uCFqoct5$4218deb15b213dc5c05259e301cb9b50c03db6c2ac9dc7125c5cec0460346e4aec51b513626ba4e6479ffc1d972e37c47120e6c4b16720e9c843b88d5bb3f731','Bachelor of Science in Computer Engineering','2CpE-B','2nd Year',NULL,'Pending');
INSERT INTO "registration" VALUES ('M2021-49563','Student','Ma. Sophia Cecilia','Tolentino','scrypt:32768:8:1$i9pp0t3VRHhcTqQp$e57527dff23ac111b631469d358e7429bb918dc859b0e14b26fba992dfc51cdef29cbb899d4aa4d333725f0b5123f0950ca01b106c2dfd6c4e3281934ea15dd1','Bachelor of Science in Computer Engineering','CpE-A','2',NULL,'Pending');
INSERT INTO "registration" VALUES ('M2023-01446','Student','Sophia','Tolentino','scrypt:32768:8:1$l9QrAcJDJ435j27n$161dc540ba853cb88bcafc52539af1ebe878d55ecd7c888eb128347da0104ead8287ef4086dd236a0d4a30277f2cce020741a6ce68907c2eff079574ce32f2e5','Bachelor of Science in Computer Engineering','CpEA','2',NULL,'Approved');
INSERT INTO "student_answers" VALUES (27,145,'M2025-00001',50,'Hi','correct');
INSERT INTO "student_answers" VALUES (28,145,'M2025-00001',51,'Photosynthesis','correct');
INSERT INTO "student_answers" VALUES (29,145,'M2025-00001',52,'I don''t know.','correct');
INSERT INTO "student_answers" VALUES (30,145,'M2025-00001',53,'choice1',NULL);
INSERT INTO "student_answers" VALUES (31,145,'M2025-00001',54,'choice3',NULL);
COMMIT;
