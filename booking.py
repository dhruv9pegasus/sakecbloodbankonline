"""
Blood Booking Module — Reserve, manage and track blood unit bookings
"""

import streamlit as st
import pandas as pd
from datetime import date, datetime, timedelta
from utils.database import (
    get_conn, generate_id, get_inventory_summary, get_inventory,
    get_all_patients, get_patient_by_user_id, update_inventory_item,
    add_notification
)


BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]

# ─── DB helpers specific to bookings ────────────────────────────────────────────

def create_booking_table():
    conn = get_conn()
    conn.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id TEXT PRIMARY KEY,
        patient_id TEXT,
        patient_name TEXT,
        blood_group TEXT NOT NULL,
        units_booked INTEGER NOT NULL,
        inventory_id TEXT,
        booking_date TEXT,
        scheduled_date TEXT,
        hospital TEXT,
        purpose TEXT,
        status TEXT DEFAULT 'active' CHECK(status IN ('active','collected','cancelled','expired')),
        notes TEXT,
        created_at TEXT DEFAULT (datetime('now')),
        updated_at TEXT DEFAULT (datetime('now'))
    )
    """)
    conn.commit()
    conn.close()


def get_all_bookings():
    create_booking_table()
    conn = get_conn()
    rows = conn.execute("""
        SELECT b.*, p.name as p_name
        FROM bookings b
        LEFT JOIN patients p ON b.patient_id = p.id
        ORDER BY b.created_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_bookings_by_patient(patient_id):
    create_booking_table()
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM bookings WHERE patient_id=? ORDER BY created_at DESC", (patient_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_booking(data: dict):
    create_booking_table()
    conn = get_conn()
    bid = generate_id()
    try:
        conn.execute("""
            INSERT INTO bookings (id, patient_id, patient_name, blood_group, units_booked,
                                  inventory_id, booking_date, scheduled_date, hospital, purpose, notes)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (bid, data.get("patient_id"), data.get("patient_name"),
               data["blood_group"], data["units_booked"],
               data.get("inventory_id"), date.today().isoformat(),
               data.get("scheduled_date"), data.get("hospital"),
               data.get("purpose"), data.get("notes", "")))
        # Mark inventory as reserved if linked
        if data.get("inventory_id"):
            conn.execute("UPDATE blood_inventory SET status='reserved' WHERE id=?",
                         (data["inventory_id"],))
        conn.commit()
        return bid
    except Exception as e:
        print(e)
        return None
    finally:
        conn.close()


def update_booking_status(booking_id, status):
    conn = get_conn()
    # If collected, mark linked inventory as used
    if status == "collected":
        row = conn.execute("SELECT inventory_id FROM bookings WHERE id=?", (booking_id,)).fetchone()
        if row and row["inventory_id"]:
            conn.execute("UPDATE blood_inventory SET status='used' WHERE id=?", (row["inventory_id"],))
    elif status == "cancelled":
        row = conn.execute("SELECT inventory_id FROM bookings WHERE id=?", (booking_id,)).fetchone()
        if row and row["inventory_id"]:
            conn.execute("UPDATE blood_inventory SET status='available' WHERE id=?", (row["inventory_id"],))
    conn.execute("UPDATE bookings SET status=?, updated_at=? WHERE id=?",
                 (status, datetime.now().isoformat(), booking_id))
    conn.commit()
    conn.close()


def get_booking_counts():
    create_booking_table()
    conn = get_conn()
    row = conn.execute("""
        SELECT
          SUM(CASE WHEN status='active' THEN 1 ELSE 0 END) as active,
          SUM(CASE WHEN status='collected' THEN 1 ELSE 0 END) as collected,
          SUM(CASE WHEN status='cancelled' THEN 1 ELSE 0 END) as cancelled
        FROM bookings
    """).fetchone()
    conn.close()
    return dict(row) if row else {"active": 0, "collected": 0, "cancelled": 0}


# ─── Page ───────────────────────────────────────────────────────────────────────

def booking_page():
    st.markdown('<div class="section-header">📅 Blood Booking & Reservation</div>', unsafe_allow_html=True)

    role = st.session_state.user_role
    user_id = st.session_state.user_id

    counts = get_booking_counts()
    c1, c2, c3 = st.columns(3)
    for col, (label, val, color) in zip([c1, c2, c3], [
        ("Active Bookings", counts.get("active") or 0, "#2196f3"),
        ("Collected", counts.get("collected") or 0, "#4caf50"),
        ("Cancelled", counts.get("cancelled") or 0, "#888"),
    ]):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value" style="color:{color};">{val}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    if role == "admin":
        tab1, tab2 = st.tabs(["📋 All Bookings", "➕ Create Booking"])
    else:
        tab1, tab2 = st.tabs(["📋 My Bookings", "➕ Book Blood"])

    # ─── Bookings List ───────────────────────────────────────────────────────────
    with tab1:
        if role == "admin":
            bookings = get_all_bookings()
            st.markdown(f"### All Bookings ({len(bookings)} total)")
            filter_status = st.selectbox("Filter by Status",
                                          ["All", "active", "collected", "cancelled", "expired"])
            if filter_status != "All":
                bookings = [b for b in bookings if b["status"] == filter_status]
        else:
            patient = get_patient_by_user_id(user_id)
            if not patient:
                st.info("Please complete your patient profile to manage bookings.")
                return
            bookings = get_bookings_by_patient(patient["id"])
            st.markdown(f"### My Bookings ({len(bookings)})")

        if not bookings:
            st.markdown("""
            <div style="text-align:center; padding:40px; color:rgba(232,213,245,0.4);">
                <div style="font-size:3rem;">📅</div>
                <p>No bookings found.</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            for b in bookings:
                status_colors = {
                    "active": "#2196f3", "collected": "#4caf50",
                    "cancelled": "#888", "expired": "#ff4d6d"
                }
                sc = status_colors.get(b["status"], "gray")
                scheduled = b.get("scheduled_date") or "Not set"
                days_until = ""
                if b.get("scheduled_date") and b["status"] == "active":
                    try:
                        diff = (date.fromisoformat(b["scheduled_date"]) - date.today()).days
                        if diff < 0:
                            days_until = f'<span style="color:#ff4d6d;">({abs(diff)}d overdue)</span>'
                        elif diff == 0:
                            days_until = '<span style="color:#ffa500;">(Today!)</span>'
                        else:
                            days_until = f'<span style="color:#4caf50;">({diff}d away)</span>'
                    except:
                        pass

                with st.expander(
                    f"📅 {b['blood_group']} — {b['units_booked']} unit(s) | "
                    f"{b.get('patient_name') or b.get('p_name','?')} | {b['status'].upper()}"
                ):
                    c_l, c_r = st.columns(2)
                    with c_l:
                        st.markdown(f"**Booking ID:** `{b['id']}`")
                        st.markdown(f"**Blood Group:** <span class='blood-badge'>{b['blood_group']}</span>", unsafe_allow_html=True)
                        st.markdown(f"**Units:** {b['units_booked']}")
                        st.markdown(f"**Purpose:** {b.get('purpose') or 'N/A'}")
                        st.markdown(f"**Hospital:** {b.get('hospital') or 'N/A'}")
                    with c_r:
                        st.markdown(f"**Status:** <span style='color:{sc}; font-weight:700;'>{b['status'].upper()}</span>", unsafe_allow_html=True)
                        st.markdown(f"**Booked On:** {b.get('booking_date','N/A')}")
                        st.markdown(f"**Scheduled:** {scheduled} {days_until}", unsafe_allow_html=True)
                        if b.get("notes"):
                            st.markdown(f"**Notes:** {b['notes']}")

                    if b["status"] == "active":
                        ba, bb = st.columns(2)
                        with ba:
                            if st.button("✅ Mark Collected", key=f"col_{b['id']}"):
                                update_booking_status(b["id"], "collected")
                                st.success("Marked as collected!")
                                st.rerun()
                        with bb:
                            if st.button("❌ Cancel Booking", key=f"cnl_{b['id']}"):
                                update_booking_status(b["id"], "cancelled")
                                st.warning("Booking cancelled. Inventory restored.")
                                st.rerun()

    # ─── Create Booking ──────────────────────────────────────────────────────────
    with tab2:
        st.markdown("### Reserve Blood Units")

        # Show available inventory
        inv_summary = get_inventory_summary()
        avail_groups = {i["blood_group"]: i["available"] for i in inv_summary if i["available"] > 0}

        if not avail_groups:
            st.error("❌ No blood units currently available for booking.")
            return

        st.markdown("**Currently Available:**")
        avail_html = '<div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:16px;">'
        for bg, qty in avail_groups.items():
            color = "#4caf50" if qty > 10 else "#ffa500" if qty > 3 else "#ff4d6d"
            avail_html += f"""
            <div style="background:rgba(255,255,255,0.04); border:1px solid {color}55;
                        border-radius:8px; padding:8px 14px; text-align:center;">
                <div style="font-weight:800; color:#ff4d6d; font-size:0.95rem;">{bg}</div>
                <div style="font-size:1.1rem; font-weight:700; color:{color};">{qty}</div>
                <div style="font-size:0.65rem; color:rgba(232,213,245,0.4);">units</div>
            </div>"""
        avail_html += "</div>"
        st.markdown(avail_html, unsafe_allow_html=True)

        # Get patient info
        patient = None
        patient_name = ""
        patient_id = None
        hospital_default = ""

        if role == "patient":
            patient = get_patient_by_user_id(user_id)
            if not patient:
                st.warning("Please complete your patient profile first.")
                return
            patient_name = patient["name"]
            patient_id = patient["id"]
            hospital_default = patient.get("hospital", "")
        elif role == "admin":
            patients = get_all_patients()
            if patients:
                pt_map = {f"{p['name']} ({p['blood_group']})": p for p in patients}
                chosen = st.selectbox("Select Patient", ["(Walk-in / Manual)"] + list(pt_map.keys()))
                if chosen != "(Walk-in / Manual)":
                    patient = pt_map[chosen]
                    patient_name = patient["name"]
                    patient_id = patient["id"]
                    hospital_default = patient.get("hospital", "")

        with st.form("booking_form"):
            c1, c2 = st.columns(2)
            with c1:
                if role == "admin" and not patient:
                    patient_name = st.text_input("Patient Name *", value=patient_name)
                else:
                    st.markdown(f"**Patient:** {patient_name}")

                blood_group = st.selectbox(
                    "Blood Group *",
                    [bg for bg in BLOOD_GROUPS if bg in avail_groups],
                    help="Only showing blood groups currently in stock"
                )
                units = st.number_input("Units to Reserve *", 1,
                                         min(10, avail_groups.get(blood_group, 1)), 1)
                purpose = st.selectbox("Purpose *", [
                    "Surgery", "Thalassemia Treatment", "Cancer Treatment",
                    "Trauma/Emergency", "Anemia Treatment", "Childbirth",
                    "Dialysis", "Other"
                ])

            with c2:
                hospital = st.text_input("Hospital *", value=hospital_default,
                                          placeholder="Hospital name")
                scheduled_date = st.date_input(
                    "Scheduled Collection Date *",
                    min_value=date.today(),
                    value=date.today() + timedelta(days=1)
                )
                notes = st.text_area("Notes (optional)", height=80)

            submitted = st.form_submit_button("📅 Reserve Blood Units", use_container_width=True)

            if submitted:
                if not patient_name or not blood_group or not hospital:
                    st.error("Please fill in all required fields.")
                elif units > avail_groups.get(blood_group, 0):
                    st.error(f"Only {avail_groups.get(blood_group, 0)} units of {blood_group} available.")
                else:
                    # Find a suitable inventory item
                    all_inv = get_inventory()
                    suitable = [
                        i for i in all_inv
                        if i["blood_group"] == blood_group
                        and i["status"] == "available"
                        and i["quantity_units"] >= units
                    ]
                    inv_id = suitable[0]["id"] if suitable else None

                    bid = create_booking({
                        "patient_id": patient_id,
                        "patient_name": patient_name,
                        "blood_group": blood_group,
                        "units_booked": units,
                        "inventory_id": inv_id,
                        "scheduled_date": scheduled_date.isoformat(),
                        "hospital": hospital,
                        "purpose": purpose,
                        "notes": notes,
                    })
                    if bid:
                        st.success(f"✅ Booking confirmed! Reference ID: `{bid}`")
                        st.info(f"📅 Scheduled for collection on **{scheduled_date.strftime('%d %B %Y')}** at {hospital}")
                        add_notification(
                            patient_id, "patient",
                            "Blood Booking Confirmed",
                            f"{units} unit(s) of {blood_group} reserved for {scheduled_date}",
                            "info"
                        )
                        st.rerun()
                    else:
                        st.error("Failed to create booking. Please try again.")
