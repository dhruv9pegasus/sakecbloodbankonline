"""
Report Export Module — Generate downloadable CSV reports and summaries
"""

import streamlit as st
import pandas as pd
import io
from datetime import date, datetime
from utils.database import (
    get_all_donors, get_all_patients, get_inventory,
    get_inventory_summary, get_all_requests, get_emergency_requests,
    get_expiring_stock, get_donation_stats, get_demand_history
)
from utils.ai_utils import get_stock_status, predict_blood_demand


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode()


def reports_export_page():
    st.markdown('<div class="section-header">📤 Export Reports</div>', unsafe_allow_html=True)

    if st.session_state.user_role != "admin":
        st.warning("⚠️ Report export is available to admins only.")
        return

    st.markdown("*Download system data as CSV files for offline analysis, auditing and compliance.*")
    st.markdown("<br>", unsafe_allow_html=True)

    # ─── Report Cards ─────────────────────────────────────────────────────────────
    reports = [
        {
            "icon": "🩸",
            "title": "Blood Inventory Report",
            "desc": "Full inventory list with blood groups, quantities, expiry dates and storage locations.",
            "key": "inventory",
        },
        {
            "icon": "👥",
            "title": "Donor Directory",
            "desc": "All registered donors with contact details, blood groups, city and donation history.",
            "key": "donors",
        },
        {
            "icon": "🏥",
            "title": "Patient Registry",
            "desc": "All registered patients with hospital, blood group and medical condition.",
            "key": "patients",
        },
        {
            "icon": "📋",
            "title": "Blood Requests Log",
            "desc": "All blood requests with priority, status, hospital and dates.",
            "key": "requests",
        },
        {
            "icon": "🚨",
            "title": "Emergency Request Log",
            "desc": "All emergency blood requests with contact, hospital, city and resolution status.",
            "key": "emergencies",
        },
        {
            "icon": "⚠️",
            "title": "Expiry Alert Report",
            "desc": "Blood units expiring within 30 days, sorted by urgency.",
            "key": "expiry",
        },
        {
            "icon": "📊",
            "title": "Inventory Summary",
            "desc": "Aggregated totals per blood group — available, reserved, expired.",
            "key": "inv_summary",
        },
        {
            "icon": "🤖",
            "title": "AI Demand Forecast",
            "desc": "ML-predicted demand for all 8 blood groups over next 3 months.",
            "key": "forecast",
        },
    ]

    col1, col2 = st.columns(2)
    for i, report in enumerate(reports):
        with (col1 if i % 2 == 0 else col2):
            st.markdown(f"""
            <div class="blood-card" style="min-height:100px;">
                <div style="display:flex; align-items:flex-start; gap:12px;">
                    <div style="font-size:2rem; flex-shrink:0;">{report['icon']}</div>
                    <div style="flex:1;">
                        <div style="font-weight:700; color:#f5e6ff; font-size:1rem; margin-bottom:4px;">
                            {report['title']}
                        </div>
                        <div style="color:rgba(232,213,245,0.6); font-size:0.83rem; line-height:1.4;">
                            {report['desc']}
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            csv_data = _generate_report(report["key"])
            if csv_data is not None:
                filename = f"bloodlink_{report['key']}_{date.today().isoformat()}.csv"
                st.download_button(
                    label=f"⬇️ Download {report['title']}",
                    data=csv_data,
                    file_name=filename,
                    mime="text/csv",
                    key=f"dl_{report['key']}",
                    use_container_width=True,
                )
            st.markdown("<br>", unsafe_allow_html=True)

    # ─── Preview Section ─────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 🔍 Preview Report")
    preview_choice = st.selectbox(
        "Select report to preview",
        [r["title"] for r in reports]
    )
    preview_key = next(r["key"] for r in reports if r["title"] == preview_choice)

    if st.button("👁️ Preview Data", use_container_width=True):
        df = _get_dataframe(preview_key)
        if df is not None and not df.empty:
            st.markdown(f"*Showing first 20 rows of **{preview_choice}** ({len(df)} total rows)*")
            st.dataframe(df.head(20), use_container_width=True, hide_index=True)
        else:
            st.info("No data available for this report.")

    # ─── System Summary Card ──────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 📌 System Snapshot")
    donors = get_all_donors()
    patients = get_all_patients()
    requests = get_all_requests()
    inv = get_inventory_summary()
    emergencies = get_emergency_requests()

    total_units = sum(i["available"] for i in inv)
    pending = len([r for r in requests if r["status"] == "pending"])
    active_em = len([e for e in emergencies if e["status"] == "active"])
    total_donations = sum(d.get("total_donations", 0) for d in donors)

    snap_html = f"""
    <div style="background:rgba(255,255,255,0.02); border:1px solid rgba(220,20,60,0.2);
                border-radius:14px; padding:24px; margin:10px 0;">
        <div style="font-family:'Space Grotesk',sans-serif; font-size:1rem; font-weight:700;
                    color:#ff4d6d; margin-bottom:16px;">
            BloodLink System Snapshot — {datetime.now().strftime('%d %B %Y, %H:%M')}
        </div>
        <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:16px;">
            {"".join(f'''
            <div style="text-align:center; padding:12px; background:rgba(220,20,60,0.07);
                        border-radius:10px; border:1px solid rgba(220,20,60,0.15);">
                <div style="font-size:1.6rem; font-weight:800; color:#ff4d6d;">{val}</div>
                <div style="font-size:0.72rem; color:rgba(232,213,245,0.5); margin-top:4px;
                            text-transform:uppercase; letter-spacing:0.5px;">{label}</div>
            </div>''' for val, label in [
                (len(donors), "Donors"),
                (len(patients), "Patients"),
                (total_units, "Blood Units"),
                (total_donations, "Total Donations"),
                (pending, "Pending Requests"),
                (active_em, "Active Emergencies"),
                (len([i for i in inv if i["available"] <= 5]), "Critical Stock"),
                (len(get_expiring_stock(7)), "Expiring ≤7d"),
            ])}
        </div>
    </div>
    """
    st.markdown(snap_html, unsafe_allow_html=True)

    # Export full snapshot as text
    snapshot_text = f"""BLOODLINK CLOUD — SYSTEM SNAPSHOT
Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}
{'='*50}

PEOPLE
  Registered Donors:   {len(donors)}
  Registered Patients: {len(patients)}
  Total Donations:     {total_donations}

BLOOD INVENTORY
  Total Available Units: {total_units}
"""
    for i in inv:
        label, _, _ = get_stock_status(i["available"])
        snapshot_text += f"  {i['blood_group']:4s}: {i['available']:3d} units ({label})\n"

    snapshot_text += f"""
OPERATIONS
  Pending Requests:    {pending}
  Active Emergencies:  {active_em}
  Expiring ≤7 days:    {len(get_expiring_stock(7))}

{'='*50}
BloodLink Cloud Blood Bank Management System
"""
    st.download_button(
        "⬇️ Download Full System Snapshot (.txt)",
        data=snapshot_text.encode(),
        file_name=f"bloodlink_snapshot_{date.today().isoformat()}.txt",
        mime="text/plain",
        use_container_width=True,
    )


def _generate_report(key: str) -> bytes | None:
    df = _get_dataframe(key)
    if df is None or df.empty:
        return None
    return to_csv_bytes(df)


def _get_dataframe(key: str) -> pd.DataFrame | None:
    if key == "inventory":
        data = get_inventory()
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        cols = ["id", "blood_group", "quantity_units", "status", "storage_location",
                "collection_date", "expiry_date", "donor_name", "notes", "created_at"]
        return df[[c for c in cols if c in df.columns]]

    elif key == "donors":
        data = get_all_donors()
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        cols = ["id", "name", "blood_group", "age", "gender", "phone", "email",
                "city", "state", "pincode", "last_donation_date", "total_donations",
                "is_available", "registered_at"]
        return df[[c for c in cols if c in df.columns]]

    elif key == "patients":
        data = get_all_patients()
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        cols = ["id", "name", "blood_group", "age", "gender", "phone", "email",
                "city", "hospital", "doctor_name", "medical_condition", "registered_at"]
        return df[[c for c in cols if c in df.columns]]

    elif key == "requests":
        data = get_all_requests()
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        cols = ["id", "patient_name", "blood_group", "units_required", "units_fulfilled",
                "priority", "status", "hospital", "reason", "required_by_date", "created_at"]
        return df[[c for c in cols if c in df.columns]]

    elif key == "emergencies":
        data = get_emergency_requests()
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        cols = ["id", "requester_name", "requester_phone", "blood_group", "units_needed",
                "hospital", "city", "description", "status", "created_at", "resolved_at"]
        return df[[c for c in cols if c in df.columns]]

    elif key == "expiry":
        data = get_expiring_stock(30)
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        df["days_to_expiry"] = pd.to_datetime(df["expiry_date"]).apply(
            lambda x: (x.date() - date.today()).days
        )
        cols = ["id", "blood_group", "quantity_units", "expiry_date", "days_to_expiry",
                "storage_location", "status"]
        return df[[c for c in cols if c in df.columns]].sort_values("days_to_expiry")

    elif key == "inv_summary":
        data = get_inventory_summary()
        if not data:
            return pd.DataFrame()
        df = pd.DataFrame(data)
        df.columns = ["blood_group", "available", "reserved", "expired", "total_entries"]
        df["status"] = df["available"].apply(lambda u: get_stock_status(u)[0])
        return df

    elif key == "forecast":
        history = get_demand_history()
        rows = []
        for bg in ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]:
            preds = predict_blood_demand(history, bg, 3)
            for p in preds:
                rows.append({"blood_group": bg, **p})
        return pd.DataFrame(rows) if rows else pd.DataFrame()

    return None
