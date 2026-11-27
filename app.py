"""Job Application Tracker - Python + Streamlit + MySQL

First time:  python setup_db.py      (creates the database and imports the Excel data)
Then run:    streamlit run app.py
"""
import io
from datetime import date, timedelta

import altair as alt
import pandas as pd
import streamlit as st

import db
import queries

STATUSES = ["Applied", "Interview", "Offer", "Rejected"]
DATE_COLS = ["Application_Date", "Interview_Date", "Follow_Up_Date"]
DEFAULT_REMARKS = {
    "Applied": "Application submitted",
    "Interview": "Interview scheduled",
    "Offer": "Offer received",
    "Rejected": "Rejection received",
}

BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
STATUS_COLORS = alt.Scale(domain=STATUSES, range=[BLUE, ORANGE, AQUA, YELLOW])

st.set_page_config(page_title="Job Application Tracker", page_icon="📌", layout="wide")


def show_df(df: pd.DataFrame):
    """Display a dataframe with clean dates."""
    out = df.copy()
    for c in DATE_COLS:
        if c in out:
            out[c] = out[c].dt.strftime("%d-%b-%Y").fillna("")
    st.dataframe(out, use_container_width=True, hide_index=True)


# ---------- Load data from MySQL ----------
try:
    df = db.fetch_all()
except Exception as e:
    st.error("MySQL shi connect hot nahi ❌")
    st.write("1) MySQL chalu ahe ka?  2) db_config.py madhe PASSWORD barobar ahe ka?  "
             "3) `python setup_db.py` chalvla ahe ka?")
    st.code(str(e))
    st.stop()

# ---------- Sidebar ----------
st.sidebar.title("📌 Job Tracker")
st.sidebar.caption("Database: MySQL")
page = st.sidebar.radio(
    "Menu",
    ["Dashboard", "All Applications", "Add Application", "Update Status",
     "Interviews & Follow-ups", "Reports"],
)

# ---------- Dashboard ----------
if page == "Dashboard":
    st.title("📊 Dashboard")
    total = len(df)
    counts = df["Application_Status"].value_counts()
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Applications", total)
    c2.metric("Applied", int(counts.get("Applied", 0)))
    c3.metric("Interview", int(counts.get("Interview", 0)))
    c4.metric("Offer", int(counts.get("Offer", 0)))
    c5.metric("Rejected", int(counts.get("Rejected", 0)))

    if total:
        responded = int(counts.get("Interview", 0) + counts.get("Offer", 0))
        st.caption(
            f"Interview/Offer rate: **{responded / total:.0%}**  |  "
            f"Offer rate: **{counts.get('Offer', 0) / total:.0%}**"
        )

    # Each chart in its own tab, each with a different chart type
    tab1, tab2, tab3, tab4 = st.tabs(["Status share", "Per month", "Job source", "Top companies"])

    with tab1:  # donut
        st.subheader("Status share")
        status_df = counts.reindex(STATUSES).fillna(0).rename_axis("Status").reset_index(name="Applications")
        if status_df["Applications"].sum() > 0:
            status_df["Share"] = status_df["Applications"] / status_df["Applications"].sum()
            donut = alt.Chart(status_df).mark_arc(innerRadius=70, padAngle=0.02).encode(
                theta=alt.Theta("Applications:Q"),
                color=alt.Color("Status:N", scale=STATUS_COLORS, sort=STATUSES,
                                legend=alt.Legend(title=None)),
                tooltip=["Status", "Applications", alt.Tooltip("Share:Q", format=".0%")],
            ).properties(height=340)
            st.altair_chart(donut, use_container_width=True)

    with tab2:  # line
        st.subheader("Applications per month")
        monthly = df.groupby(df["Application_Date"].dt.to_period("M")).size().rename("Applications").reset_index()
        monthly["Month"] = monthly["Application_Date"].astype(str)
        monthly = monthly[["Month", "Applications"]]
        line = alt.Chart(monthly).mark_line(
            color=BLUE, strokeWidth=2, point=alt.OverlayMarkDef(color=BLUE, size=90)
        ).encode(
            x=alt.X("Month:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Applications:Q", title=None, scale=alt.Scale(domainMin=0)),
            tooltip=["Month", "Applications"],
        ).properties(height=340)
        st.altair_chart(line, use_container_width=True)

    with tab3:  # grouped bar
        st.subheader("Applications and offers by job source")
        src = df.groupby("Job_Source").agg(
            Applications=("Application_ID", "count"),
            Offers=("Application_Status", lambda x: int((x == "Offer").sum())),
        ).reset_index()
        order = src.sort_values("Applications", ascending=False)["Job_Source"].tolist()
        src_long = src.melt(id_vars="Job_Source", var_name="Type", value_name="Count")
        grouped = alt.Chart(src_long).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
            x=alt.X("Job_Source:N", title=None, sort=order, axis=alt.Axis(labelAngle=0)),
            xOffset="Type:N",
            y=alt.Y("Count:Q", title=None),
            color=alt.Color("Type:N",
                            scale=alt.Scale(domain=["Applications", "Offers"], range=[BLUE, ORANGE]),
                            legend=alt.Legend(title=None, orient="top")),
            tooltip=["Job_Source", "Type", "Count"],
        ).properties(height=340)
        st.altair_chart(grouped, use_container_width=True)

    with tab4:  # horizontal bar
        st.subheader("Top 10 companies")
        top = df["Company_Name"].value_counts().head(10).rename_axis("Company").reset_index(name="Applications")
        hbar = alt.Chart(top).mark_bar(color=BLUE, cornerRadiusEnd=3).encode(
            x=alt.X("Applications:Q", title=None),
            y=alt.Y("Company:N", sort="-x", title=None),
            tooltip=["Company", "Applications"],
        ).properties(height=340)
        st.altair_chart(hbar, use_container_width=True)

# ---------- All applications ----------
elif page == "All Applications":
    st.title("📋 All Applications")
    f1, f2, f3, f4 = st.columns(4)
    status_f = f1.multiselect("Status", STATUSES)
    source_f = f2.multiselect("Job source", sorted(df["Job_Source"].unique()))
    loc_f = f3.multiselect("Location", sorted(df["Location"].unique()))
    search = f4.text_input("Search company / role")

    view = df
    if status_f:
        view = view[view["Application_Status"].isin(status_f)]
    if source_f:
        view = view[view["Job_Source"].isin(source_f)]
    if loc_f:
        view = view[view["Location"].isin(loc_f)]
    if search:
        mask = view["Company_Name"].str.contains(search, case=False) | view[
            "Job_Role"
        ].str.contains(search, case=False)
        view = view[mask]

    st.write(f"Showing **{len(view)}** of {len(df)} applications")
    show_df(view)

# ---------- Add ----------
elif page == "Add Application":
    st.title("➕ Add New Application")
    with st.form("add_form", clear_on_submit=True):
        a, b = st.columns(2)
        company = a.text_input("Company name *")
        role = b.text_input("Job role *")
        location = a.text_input("Location")
        source = b.selectbox(
            "Job source",
            sorted(set(df["Job_Source"]) | {"LinkedIn", "Naukri", "Indeed", "Internshala", "Company Website"}),
        )
        level = a.selectbox("Experience level", ["Fresher", "1-2 Years", "3+ Years"])
        ctc = b.number_input("Expected CTC (INR / year)", min_value=0, step=10000, value=300000)
        applied_on = a.date_input("Application date", value=date.today())
        status = b.selectbox("Status", STATUSES)
        interview = a.date_input("Interview date (optional)", value=None)
        followup = b.date_input("Follow-up date (optional)", value=None)
        remarks = st.text_input("Remarks (blank = auto)")
        submitted = st.form_submit_button("Save application")

    if submitted:
        if not company.strip() or not role.strip():
            st.error("Company name ani Job role he doghe compulsory ahet.")
        else:
            new_id = db.insert_application(
                company.strip(), role.strip(), location.strip(), applied_on, source, level,
                status, int(ctc), interview, followup,
                remarks.strip() or DEFAULT_REMARKS[status],
            )
            st.success(f"Application #{new_id} MySQL madhe save zhala ✅")

# ---------- Update ----------
elif page == "Update Status":
    st.title("✏️ Update Application")
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))
    labels = {
        int(r.Application_ID): f"#{r.Application_ID} - {r.Company_Name} - {r.Job_Role} ({r.Application_Status})"
        for r in df.itertuples()
    }
    app_id = st.selectbox("Select application", list(labels), format_func=lambda i: labels[i], index=None)
    if app_id is not None:
        row = df[df["Application_ID"] == app_id].iloc[0]
        with st.form("update_form"):
            status = st.selectbox("Status", STATUSES, index=STATUSES.index(row["Application_Status"]))
            cur_i = row["Interview_Date"].date() if pd.notna(row["Interview_Date"]) else None
            cur_f = row["Follow_Up_Date"].date() if pd.notna(row["Follow_Up_Date"]) else None
            interview = st.date_input("Interview date", value=cur_i)
            followup = st.date_input("Follow-up date", value=cur_f)
            clear_i = st.checkbox("Interview date kadhun taka (clear)")
            clear_f = st.checkbox("Follow-up date kadhun taka (clear)")
            remarks = st.text_input("Remarks", value=row["Remarks"] if pd.notna(row["Remarks"]) else "")
            ok = st.form_submit_button("Update")
        if ok:
            db.update_application(
                int(app_id), status,
                None if clear_i else interview,
                None if clear_f else followup,
                remarks.strip() or DEFAULT_REMARKS[status],
            )
            st.success("Updated ✅")

        if st.button("🗑 Delete this application"):
            deleted = db.delete_application(int(app_id))
            if deleted:
                st.session_state["flash"] = f"Application #{app_id} delete zhala ✅"
                st.rerun()  # reload so the deleted row disappears from the list
            else:
                st.error("Delete zhala nahi: ha application database madhe sapadla nahi.")

# ---------- Interviews & follow-ups ----------
elif page == "Interviews & Follow-ups":
    st.title("📅 Interviews & Follow-ups")
    today = pd.Timestamp(date.today())
    cols = ["Application_ID", "Company_Name", "Job_Role", "Location",
            "Application_Status", "Interview_Date", "Follow_Up_Date", "Remarks"]

    st.subheader("Upcoming interviews")
    up = df[(df["Interview_Date"] >= today) & (df["Application_Status"] == "Interview")]
    if up.empty:
        st.info("Konatahi upcoming interview nahi.")
    else:
        show_df(up.sort_values("Interview_Date")[cols])

    active = df["Application_Status"].isin(["Applied", "Interview"])

    st.subheader("⏰ Next 7 days follow-ups")
    soon = df[active & (df["Follow_Up_Date"] >= today)
              & (df["Follow_Up_Date"] <= today + timedelta(days=7))]
    if soon.empty:
        st.info("Pudhchya 7 divasat konatahi follow-up nahi.")
    else:
        show_df(soon.sort_values("Follow_Up_Date")[cols])

    st.subheader("⚠️ Overdue follow-ups (date nighun geli)")
    overdue = df[active & (df["Follow_Up_Date"] < today)]
    st.caption(f"{len(overdue)} applications. Status ya Update Status page var badla mhanje hi list kami hoil.")
    if overdue.empty:
        st.info("Konatahi follow-up overdue nahi.")
    else:
        show_df(overdue.sort_values("Follow_Up_Date")[cols])

    st.subheader("Offers")
    show_df(df[df["Application_Status"] == "Offer"][cols])

# ---------- Reports ----------
elif page == "Reports":
    st.title("📑 Reports")
    st.caption("Ya reports SQL GROUP BY queries ne MySQL madhun yetat.")
    summaries = {title: db.run_query(sql) for title, sql in queries.SUMMARIES.items()}
    for title, table in summaries.items():
        st.subheader(title)
        st.dataframe(table, use_container_width=True, hide_index=True)

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl", date_format="YYYY-MM-DD", datetime_format="YYYY-MM-DD") as w:
        df.to_excel(w, sheet_name="All_Applications", index=False)
        for title, table in summaries.items():
            table.to_excel(w, sheet_name=title.replace("By ", "")[:31].title(), index=False)
    d1, d2 = st.columns(2)
    d1.download_button("⬇ Download report (Excel)", buf.getvalue(),
                       file_name="job_application_report.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    d2.download_button("⬇ Download data (CSV)", df.to_csv(index=False).encode(),
                       file_name="job_applications.csv", mime="text/csv")
