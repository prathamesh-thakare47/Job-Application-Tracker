"""All SQL used by the project in one place."""

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS job_applications (
    Application_ID     INT AUTO_INCREMENT PRIMARY KEY,
    Company_Name       VARCHAR(100) NOT NULL,
    Job_Role           VARCHAR(100) NOT NULL,
    Location           VARCHAR(100),
    Application_Date   DATE,
    Job_Source         VARCHAR(50),
    Experience_Level   VARCHAR(30),
    Application_Status ENUM('Applied','Interview','Offer','Rejected') NOT NULL,
    Expected_CTC       INT,
    Interview_Date     DATE NULL,
    Follow_Up_Date     DATE NULL,
    Remarks            VARCHAR(255)
)
"""

# Used by setup_db.py to import the Excel rows (positional placeholders)
IMPORT_INSERT = """
INSERT INTO job_applications
    (Application_ID, Company_Name, Job_Role, Location, Application_Date, Job_Source,
     Experience_Level, Application_Status, Expected_CTC, Interview_Date, Follow_Up_Date, Remarks)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

SELECT_ALL = "SELECT * FROM job_applications ORDER BY Application_ID"

INSERT = """
INSERT INTO job_applications
    (Company_Name, Job_Role, Location, Application_Date, Job_Source, Experience_Level,
     Application_Status, Expected_CTC, Interview_Date, Follow_Up_Date, Remarks)
VALUES
    (%(company)s, %(role)s, %(location)s, %(applied_on)s, %(source)s, %(level)s,
     %(status)s, %(ctc)s, %(interview)s, %(followup)s, %(remarks)s)
"""

UPDATE = """
UPDATE job_applications
SET Application_Status = %(status)s,
    Interview_Date     = %(interview)s,
    Follow_Up_Date     = %(followup)s,
    Remarks            = %(remarks)s
WHERE Application_ID = %(app_id)s
"""

DELETE = "DELETE FROM job_applications WHERE Application_ID = %(app_id)s"

# Report queries (GROUP BY)
SUMMARIES = {
    "By status": """
        SELECT Application_Status, COUNT(*) AS Applications
        FROM job_applications
        GROUP BY Application_Status
        ORDER BY Applications DESC""",
    "By job source": """
        SELECT Job_Source,
               COUNT(*) AS Applications,
               SUM(CASE WHEN Application_Status = 'Offer' THEN 1 ELSE 0 END) AS Offers
        FROM job_applications
        GROUP BY Job_Source
        ORDER BY Applications DESC""",
    "By job role": """
        SELECT Job_Role,
               COUNT(*) AS Applications,
               ROUND(AVG(Expected_CTC)) AS Avg_Expected_CTC
        FROM job_applications
        GROUP BY Job_Role
        ORDER BY Applications DESC""",
    "By location": """
        SELECT Location, COUNT(*) AS Applications
        FROM job_applications
        GROUP BY Location
        ORDER BY Applications DESC""",
    "By company": """
        SELECT Company_Name, COUNT(*) AS Applications
        FROM job_applications
        GROUP BY Company_Name
        ORDER BY Applications DESC""",
}
