"""
Donor Module — Profile, Donations, AI Matching view
"""

import streamlit as st
import pandas as pd
from datetime import date, timedelta
from utils.database import (
    get_donor_by_user_id, get_all_donors, update_donor,
    get_donations_by_donor, add_donation, get_all_patients,
    get_inventory_summary, register_donor
)
from utils.ai_utils import (
    match_donors, get_donor_eligibility_days, get_stock_status
)


def donor_dashboard():
    st.markdown('<div class="section-header">🩸 Donor Portal</div>', unsafe_allow_html=True)

    role = st.session_state.user_role
    user_id = st.session_state.user_id

    if role == "admin":
        _admin_donor_management()
        return

    donor = get_donor_by_user_id(user_id)

    if not donor:
        st.info("Please complete your donor profile first.")
        _donor_registration_form(user_id)
        return

    # Profile header
    st.markdown(f"""
    <div class="blood-card" style="display:flex; align-items:center; gap:20px;">
        <div style="font-size:3rem;">🩸</div>
        <div>
            <h2 style="margin:0; color:#f5e6ff;">{donor['name']}</h2>
            <span class="blood-badge">{donor['blood_group']}</span>
            <span style="color:rgba(232,213,245,0.7); margin-left:12px;">
                {donor['city']} · {donor['gender']} · Age {donor['age']}
            </span>
        </div>
        <div style="margin-left:auto; text-align:right;">
            <div class="metric-value">{donor['total_donations']}</div>
            <div class="metric-label">Total Donations</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Eligibility check
    days_left = get_donor_eligibility_days(donor.get("last_donation_date"))
    if days_left > 0:
        st.warning(f"⏳ You can donate again in **{days_left} days** (90-day cooldown from last donation).")
    else:
        st.success("✅ You are **eligible to donate** blood right now!")

    st.markdown("<br>", unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(["👤 My Profile", "💉 Donate Blood", "📜 Donation History", "🤖 AI Matching"])

    # ─── Profile ─────────────────────────────────────────────────────────────────
    with tab1:
        st.markdown("### Update Profile")
        with st.form("donor_profile_form"):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Full Name", value=donor["name"])
                phone = st.text_input("Phone", value=donor.get("phone", ""))
                email = st.text_input("Email", value=donor.get("email", ""))
                city = st.text_input("City", value=donor.get("city", ""))
                state = st.text_input("State", value=donor.get("state", ""))
            with c2:
                age = st.number_input("Age", 18, 65, int(donor["age"]) if donor.get("age") else 25)
                gender = st.selectbox("Gender", ["Male", "Female", "Other"],
                                      index=["Male", "Female", "Other"].index(donor.get("gender", "Male")) if donor.get("gender") in ["Male", "Female", "Other"] else 0)
                pincode = st.text_input("Pincode", value=donor.get("pincode", ""))
                address = st.text_area("Address", value=donor.get("address", ""), height=80)
                is_available = st.checkbox("Available for donation", value=bool(donor.get("is_available", True)))
                medical = st.text_area("Medical Conditions (optional)", value=donor.get("medical_conditions", ""), height=60)

            if st.form_submit_button("💾 Save Profile"):
                update_donor(donor["id"], {
                    "name": name, "phone": phone, "email": email, "city": city,
                    "state": state, "age": age, "gender": gender, "pincode": pincode,
                    "address": address, "is_available": 1 if is_available else 0,
                    "medical_conditions": medical
                })
                st.success("Profile updated successfully!")
                st.rerun()

    # ─── Donate ──────────────────────────────────────────────────────────────────
    with tab2:
        st.markdown("### Record a Blood Donation")
        if days_left > 0:
            st.warning(f"⚠️ You are not eligible to donate for {days_left} more days.")

        with st.form("donation_form"):
            c1, c2 = st.columns(2)
            with c1:
                don_date = st.date_input("Donation Date", value=date.today())
                blood_group = st.text_input("Blood Group", value=donor["blood_group"], disabled=True)
            with c2:
                hospital = st.text_input("Hospital / Blood Camp", placeholder="Where did you donate?")
                units = st.number_input("Units Donated", min_value=1, max_value=2, value=1)
            notes = st.text_area("Notes (optional)", height=60)

            submitted = st.form_submit_button("💉 Record Donation")
            if submitted:
                if days_left > 0:
                    st.error(f"Cannot record donation — please wait {days_left} more days.")
                else:
                    result = add_donation({
                        "donor_id": donor["id"],
                        "blood_group": donor["blood_group"],
                        "units_donated": units,
                        "donation_date": don_date.isoformat(),
                        "hospital": hospital,
                    })
                    if result:
                        st.success("✅ Donation recorded successfully! Thank you for saving lives!")
                        st.balloons()
                        st.rerun()
                    else:
                        st.error("Failed to record donation.")

    # ─── History ─────────────────────────────────────────────────────────────────
    with tab3:
        st.markdown("### Donation History")
        donations = get_donations_by_donor(donor["id"])
        if not donations:
            st.info("No donations recorded yet. Start your journey of saving lives!")
        else:
            df = pd.DataFrame(donations)
            df = df[["donation_date", "blood_group", "units_donated", "hospital", "notes"]].copy()
            df.columns = ["Date", "Blood Group", "Units", "Hospital", "Notes"]
            st.dataframe(df, use_container_width=True, hide_index=True)

            total_units = sum(d["units_donated"] for d in donations)
            st.markdown(f"""
            <div class="blood-card" style="text-align:center;">
                <div style="font-size:2rem;">🏆</div>
                <div class="metric-value" style="color:#ff4d6d;">{total_units}</div>
                <div class="metric-label">Total Units Donated</div>
                <div style="color:rgba(232,213,245,0.7); margin-top:8px;">
                    Every unit can save up to 3 lives. You may have saved <strong style="color:#4caf50;">{total_units * 3}+</strong> lives!
                </div>
            </div>
            """, unsafe_allow_html=True)

    # ─── AI Matching ─────────────────────────────────────────────────────────────
    with tab4:
        st.markdown("### 🤖 AI Donor Matching Demo")
        st.markdown("*See how our AI ranks donors for any blood group request*")

        bg_needed = st.selectbox("Blood group needed", ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"], key="dm_bg")

        if st.button("🔍 Find Best Donors with AI"):
            all_donors = get_all_donors()
            matched = match_donors(all_donors, bg_needed, top_n=8)
            if matched:
                st.success(f"Found {len(matched)} compatible donors ranked by AI score")
                for i, d in enumerate(matched):
                    score_color = "#4caf50" if d["ai_score"] >= 50 else "#ffa500" if d["ai_score"] >= 30 else "#ff4d6d"
                    avail = "✅ Available" if d.get("is_available") else "❌ Unavailable"
                    st.markdown(f"""
                    <div class="blood-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <div>
                                <strong>#{i+1} {d['name']}</strong>
                                <span class="blood-badge" style="margin-left:10px;">{d['blood_group']}</span>
                                <span style="color:rgba(232,213,245,0.7); margin-left:10px;">
                                    📍 {d.get('city','N/A')} · 📱 {d.get('phone','N/A')} · {avail}
                                </span>
                            </div>
                            <div style="text-align:right;">
                                <div style="font-size:1.5rem; font-weight:700; color:{score_color}; font-family:'Space Grotesk',sans-serif;">
                                    {d['ai_score']:.0f}
                                </div>
                                <div style="font-size:0.7rem; color:rgba(232,213,245,0.5);">AI SCORE</div>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.warning("No compatible donors found.")


def _donor_registration_form(user_id):
    st.markdown("### Complete Your Donor Profile")
    with st.form("new_donor_form"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Full Name *")
            blood_group = st.selectbox("Blood Group *", ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"])
            phone = st.text_input("Phone *")
            email = st.text_input("Email")
            city = st.text_input("City *")
        with c2:
            age = st.number_input("Age *", 18, 65, 25)
            gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            state = st.text_input("State")
            pincode = st.text_input("Pincode")
            address = st.text_area("Address", height=80)

        if st.form_submit_button("📋 Register as Donor"):
            if name and blood_group and phone and city:
                register_donor({
                    "name": name, "blood_group": blood_group, "age": age,
                    "gender": gender, "phone": phone, "email": email,
                    "address": address, "city": city, "state": state, "pincode": pincode,
                }, user_id=user_id)
                st.success("Registered as donor!")
                st.rerun()
            else:
                st.error("Please fill in all required fields.")


def _admin_donor_management():
    st.markdown("### All Donors")
    donors = get_all_donors()
    if not donors:
        st.info("No donors registered yet.")
        return

    # Search/Filter
    c1, c2 = st.columns(2)
    with c1:
        search = st.text_input("🔍 Search by name/city", placeholder="Type to search...")
    with c2:
        filter_bg = st.selectbox("Filter by Blood Group", ["All", "A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"])

    filtered = donors
    if search:
        filtered = [d for d in filtered if search.lower() in d["name"].lower() or search.lower() in (d.get("city") or "").lower()]
    if filter_bg != "All":
        filtered = [d for d in filtered if d["blood_group"] == filter_bg]

    st.markdown(f"*Showing {len(filtered)} of {len(donors)} donors*")

    for d in filtered:
        avail_color = "#4caf50" if d.get("is_available") else "#888"
        avail_text = "Available" if d.get("is_available") else "Unavailable"
        st.markdown(f"""
        <div class="blood-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div>
                    <strong style="color:#f5e6ff;">{d['name']}</strong>
                    <span class="blood-badge" style="margin-left:10px; font-size:0.85rem;">{d['blood_group']}</span>
                    <span style="color:rgba(232,213,245,0.6); font-size:0.85rem; margin-left:10px;">
                        {d.get('city','N/A')} · 📱 {d.get('phone','N/A')} · {d['gender']} · Age {d.get('age','?')}
                    </span>
                </div>
                <div style="text-align:right;">
                    <span style="color:{avail_color}; font-size:0.85rem;">● {avail_text}</span><br>
                    <span style="color:rgba(232,213,245,0.5); font-size:0.8rem;">{d.get('total_donations',0)} donations</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
