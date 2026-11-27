# Job Application Tracker

A web application built with **Python, Streamlit, MySQL, Pandas, and Altair** to track job applications, interview dates, follow-ups, and reports in one place.

## Features
- **Dashboard:** KPIs (Total, Applied, Interview, Offer, Rejected) and 4 interactive Altair charts.
- **All Applications:** Search and filter applications by status, job source, location, company, or role.
- **Add Application:** Add new applications directly into MySQL.
- **Update Status:** Update status, interview/follow-up dates, remarks, or delete applications.
- **Interviews & Follow-ups:** Track upcoming interviews, 7-day follow-ups, overdue follow-ups, and offers.
- **Reports:** SQL `GROUP BY` summaries with Excel (`.xlsx`) and CSV export.

## How to Run
1. Install Python and MySQL Server.
2. Add your MySQL password in `db_config.py`.
3. Run:
   ```bash
   pip install -r requirements.txt
   python setup_db.py
   streamlit run app.py
   ```
4. Open `http://localhost:8501` in your browser.
