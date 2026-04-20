"""
Patient Module — Profile, Blood Requests, Search
"""

import streamlit as st
import pandas as pd
from datetime import date, timedelta
from utils.database import (
    get_patient_by_user_id, update_patient, get_requests_by_patient,
    create_blood_request, get_inventory_summary, get_all_donors,
    update_request_status, register_patient, get_all_patients
)
from utils.ai_utils import match_donors, get_stock_status


def patient_dashboard():
    st.markdown('<div class="section-header">🏥 Patient Portal</div>', unsafe_allow_html=True)

    role = st.session_state.user_role
    user_id = st.session_state.user_id

    if role == "admin":
        _admin_patient_management()
        return

    patient = get_patient_by_user_id(user_id)

    if not patient:
        st.info("Please complete your patient profile first.")
        _patient_registration_form(user_id)
        return

    # Header
    st.markdown(f"""
    <div class="blood-card" style="display:flex; align-items:center; gap:20px;">
        <div style="font-size:3rem;">🏥</div>
        <div>
            <h2 style="margin:0; color:#f5e6ff;">{patient['name']}</h2>
            <span class="blood-badge">{patient['blood_group']}</span>
            <span style="color:rgba(232,213,245,0.7); margin-left:12px;">
                {patient.get('hospital','N/A')} · {patient.get('city','N/A')}
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(["👤 My Profile", "📋 Request Blood", "📂 My Requests", "🔍 Find Donors"])

    # ─── Profile ─────────────────────────────────────────────────────────────────
    with tab1:
        with st.form("patient_profile_form"):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Full Name", value=patient["name"])
                phone = st.text_input("Phone", value=patient.get("phone", ""))
                email = st.text_input("Email", value=patient.get("email", ""))
                city = st.text_input("City", value=patient.get("city", ""))
            with c2:
                age = st.number_input("Age", 1, 120, int(patient["age"]) if patient.get("age") else 30)
                gender = st.selectbox("Gender", ["Male", "Female", "Other"],
                                      index=["Male", "Female", "Other"].index(patient.get("gender", "Male")) if patient.get("gender") in ["Male", "Female", "Other"] else 0)
                hospital = st.text_input("Hospital", value=patient.get("hospital", ""))
                doctor = st.text_input("Doctor Name", value=patient.get("doctor_name", ""))
                condition = st.text_area("Medical Condition", value=patient.get("medical_condition", ""), height=60)

            if st.form_submit_button("💾 Save Profile"):
                update_patient(patient["id"], {
                    "name": name, "phone": phone, "email": email,
                    "city": city, "age": age, "gender": gender,
                    "hospital": hospital, "doctor_name": doctor,
                    "medical_condition": condition
                })
                st.success("Profile updated!")
                st.rerun()

    # ─── Request Blood ────────────────────────────────────────────────────────────
    with tab2:
        st.markdown("### Submit Blood Request")

        with st.form("blood_request_form"):
            c1, c2 = st.columns(2)
            with c1:
                blood_group = st.selectbox("Blood Group Needed *",
                                           ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"],
                                           index=["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"].index(patient["blood_group"]))
                units = st.number_input("Units Required *", 1, 10, 1)
                priority = st.selectbox("Priority *", ["normal", "urgent", "critical"])
            with c2:
                hospital = st.text_input("Hospital *", value=patient.get("hospital", ""))
                required_by = st.date_input("Required By Date *", min_value=date.today(),
                                             value=date.today() + timedelta(days=3))
                reason = st.text_input("Reason / Diagnosis")

            notes = st.text_area("Additional Notes", height=60)

            if st.form_submit_button("📋 Submit Request"):
                if blood_group and units and hospital:
                    rid = create_blood_request({
                        "patient_id": patient["id"],
                        "patient_name": patient["name"],
                        "blood_group": blood_group,
                        "units_required": units,
                        "priority": priority,
                        "hospital": hospital,
                        "reason": reason,
                        "notes": notes,
                        "required_by_date": required_by.isoformat(),
                    })
                    if rid:
                        st.success(f"✅ Blood request submitted! Request ID: `{rid}`")
                        if priority in ["urgent", "critical"]:
                            st.warning("🚨 Your request is marked urgent/critical. Admin has been notified.")
                    else:
                        st.error("Failed to submit request.")
                else:
                    st.error("Please fill in all required fields.")

    # ─── My Requests ──────────────────────────────────────────────────────────────
    with tab3:
        st.markdown("### My Blood Requests")
        reqs = get_requests_by_patient(patient["id"])
        if not reqs:
            st.info("No requests submitted yet.")
        else:
            for req in reqs:
                priority_color = {"critical": "#ff4d6d", "urgent": "#ff8c00", "normal": "#4caf50"}.get(req["priority"], "gray")
                status_color = {"pending": "#ffa500", "approved": "#4caf50", "fulfilled": "#2196f3", "cancelled": "#888"}.get(req["status"], "gray")
                with st.expander(f"🩸 {req['blood_group']} — {req['units_required']} units | {req['priority'].upper()} | {req['status'].upper()}"):
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown(f"**Request ID:** `{req['id']}`")
                        st.markdown(f"**Blood Group:** `{req['blood_group']}`")
                        st.markdown(f"**Units:** {req['units_required']}")
                        st.markdown(f"**Priority:** <span style='color:{priority_color};'>{req['priority'].upper()}</span>", unsafe_allow_html=True)
                    with c2:
                        st.markdown(f"**Status:** <span style='color:{status_color};'>{req['status'].upper()}</span>", unsafe_allow_html=True)
                        st.markdown(f"**Hospital:** {req.get('hospital','N/A')}")
                        st.markdown(f"**Required By:** {req.get('required_by_date','N/A')}")
                        st.markdown(f"**Submitted:** {req['created_at'][:10]}")

                    if req["status"] == "pending":
                        if st.button("❌ Cancel Request", key=f"cancel_req_{req['id']}"):
                            update_request_status(req["id"], "cancelled")
                            st.rerun()

    # ─── Find Donors ──────────────────────────────────────────────────────────────
    with tab4:
        st.markdown("### 🔍 Find Compatible Donors")
        st.markdown("*Our AI will rank the best available donors for your blood group*")

        c1, c2 = st.columns(2)
        with c1:
            search_bg = st.selectbox("Blood Group Needed",
                                      ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"],
                                      index=["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"].index(patient["blood_group"]))
        with c2:
            patient_city = st.text_input("Your city (for proximity matching)", value=patient.get("city", ""))

        if st.button("🤖 AI-Match Donors", use_container_width=True):
            all_donors = get_all_donors()
            matched = match_donors(all_donors, search_bg, top_n=10)

            if matched:
                st.success(f"✅ Found **{len(matched)}** compatible donors ranked by AI score")
                for i, d in enumerate(matched):
                    score_color = "#4caf50" if d["ai_score"] >= 50 else "#ffa500" if d["ai_score"] >= 30 else "#ff4d6d"
                    avail_text = "🟢 Available" if d.get("is_available") else "🔴 Unavailable"
                    st.markdown(f"""
                    <div class="blood-card">
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
                            <div>
                                <strong style="color:#f5e6ff; font-size:1rem;">#{i+1} {d['name']}</strong>
                                <span class="blood-badge" style="margin-left:8px;">{d['blood_group']}</span>
                                <br>
                                <span style="color:rgba(232,213,245,0.6); font-size:0.85rem;">
                                    📍 {d.get('city','N/A')} &nbsp;|&nbsp;
                                    🎂 Age {d.get('age','?')} &nbsp;|&nbsp;
                                    💉 {d.get('total_donations',0)} donations &nbsp;|&nbsp;
                                    {avail_text}
                                </span>
                            </div>
                            <div style="text-align:right;">
                                <div style="font-size:1.8rem; font-weight:800; color:{score_color}; font-family:'Space Grotesk',sans-serif;">{d['ai_score']:.0f}</div>
                                <div style="font-size:0.7rem; color:rgba(232,213,245,0.4); letter-spacing:1px;">AI SCORE</div>
                                <div style="font-size:0.8rem; color:rgba(232,213,245,0.6);">📱 {d.get('phone','N/A')}</div>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.warning("No compatible donors found for this blood group.")

        # Also show inventory availability
        st.markdown("### 🩸 Current Bank Inventory")
        inv = get_inventory_summary()
        if inv:
            for item in inv:
                avail = item["available"]
                label, emoji, level = get_stock_status(avail)
                level_color = {"critical": "#ff4d6d", "low": "#ffa500", "moderate": "#ffd700", "ok": "#4caf50"}.get(level, "gray")
                st.markdown(f"""
                <div style="display:flex; align-items:center; gap:12px; padding:8px 0; border-bottom:1px solid rgba(220,20,60,0.1);">
                    <span class="blood-badge">{item['blood_group']}</span>
                    <span style="flex:1; color:rgba(232,213,245,0.8);">{avail} units available</span>
                    <span style="color:{level_color}; font-weight:600;">{emoji} {label}</span>
                </div>
                """, unsafe_allow_html=True)


def _patient_registration_form(user_id):
    st.markdown("### Complete Your Patient Profile")
    with st.form("new_patient_form"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Full Name *")
            blood_group = st.selectbox("Blood Group *", ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"])
            phone = st.text_input("Phone *")
            email = st.text_input("Email")
            city = st.text_input("City *")
        with c2:
            age = st.number_input("Age *", 1, 120, 30)
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            hospital = st.text_input("Hospital Name *")
            doctor = st.text_input("Doctor Name")
            condition = st.text_area("Medical Condition", height=60)

        if st.form_submit_button("📋 Register as Patient"):
            if name and blood_group and phone and city and hospital:
                register_patient({
                    "name": name, "blood_group": blood_group, "age": age,
                    "gender": gender, "phone": phone, "email": email,
                    "address": "", "city": city, "hospital": hospital,
                    "doctor_name": doctor, "medical_condition": condition,
                }, user_id=user_id)
                st.success("Registered as patient!")
                st.rerun()
            else:
                st.error("Please fill in all required fields.")


def _admin_patient_management():
    st.markdown("### All Patients")
    patients = get_all_patients()
    if not patients:
        st.info("No patients registered yet.")
        return

    for p in patients:
        st.markdown(f"""
        <div class="blood-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div>
                    <strong style="color:#f5e6ff;">{p['name']}</strong>
                    <span class="blood-badge" style="margin-left:10px; font-size:0.85rem;">{p['blood_group']}</span>
                    <span style="color:rgba(232,213,245,0.6); font-size:0.85rem; margin-left:10px;">
                        🏥 {p.get('hospital','N/A')} · 📍 {p.get('city','N/A')} · {p.get('gender','')} · Age {p.get('age','?')}
                    </span>
                </div>
                <div style="text-align:right; font-size:0.8rem; color:rgba(232,213,245,0.5);">
                    📋 {p.get('medical_condition','N/A')}<br>
                    Dr. {p.get('doctor_name','N/A')}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
