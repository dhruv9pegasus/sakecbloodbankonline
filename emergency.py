"""
Emergency Blood Request Module
"""

import streamlit as st
from datetime import datetime
from utils.database import (
    get_emergency_requests, create_emergency_request, resolve_emergency,
    get_all_donors, get_inventory_summary
)
from utils.ai_utils import match_donors, get_stock_status


BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]
HOSPITALS = ["AIIMS", "Apollo Hospital", "Fortis Healthcare", "Max Hospital",
             "Manipal Hospital", "Lilavati Hospital", "KEM Hospital", "Other"]
CITIES = ["Mumbai", "Delhi", "Bangalore", "Chennai", "Kolkata", "Hyderabad", "Pune", "Ahmedabad", "Other"]


def emergency_page():
    st.markdown('<div class="section-header">🚨 Emergency Blood Request</div>', unsafe_allow_html=True)

    active = get_emergency_requests("active")
    if active:
        st.markdown(f"""
        <div class="emergency-alert" style="text-align:center; font-size:1.1rem;">
            🚨 <strong>{len(active)} ACTIVE EMERGENCIES</strong> — Donors, please check if you can help!
        </div>
        """, unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["🚨 Active Emergencies", "📢 Post Emergency", "📜 All Records"])

    # ─── Active Emergencies ───────────────────────────────────────────────────────
    with tab1:
        st.markdown("### Active Blood Emergencies")

        if not active:
            st.markdown("""
            <div style="text-align:center; padding:40px; color:rgba(232,213,245,0.5);">
                <div style="font-size:3rem;">✅</div>
                <h3>No Active Emergencies</h3>
                <p>All urgent blood needs have been resolved.</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            for e in active:
                time_since = _time_since(e["created_at"])
                st.markdown(f"""
                <div class="emergency-alert">
                    <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:10px;">
                        <div>
                            <div style="display:flex; align-items:center; gap:10px; margin-bottom:8px;">
                                <span style="font-size:1.5rem;">🚨</span>
                                <span class="blood-badge" style="font-size:1.2rem;">{e['blood_group']}</span>
                                <span style="color:#ff4d6d; font-weight:700; font-size:1.1rem;">
                                    {e['units_needed']} unit{'s' if e['units_needed']>1 else ''} needed
                                </span>
                            </div>
                            <div style="color:rgba(232,213,245,0.9);">
                                🏥 <strong>{e['hospital']}</strong> — 📍 {e.get('city','N/A')}
                            </div>
                            <div style="color:rgba(232,213,245,0.7); margin-top:4px;">
                                👤 {e['requester_name']} &nbsp;|&nbsp; 📱 {e['requester_phone']}
                            </div>
                            {f'<div style="color:rgba(232,213,245,0.6); margin-top:6px; font-style:italic;">{e["description"]}</div>' if e.get('description') else ''}
                        </div>
                        <div style="text-align:right;">
                            <div style="color:rgba(232,213,245,0.4); font-size:0.85rem;">{time_since}</div>
                            <div style="margin-top:8px; font-size:0.8rem; color:rgba(255,77,109,0.8);">
                                ID: {e['id']}
                            </div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Show compatible donors for this emergency
                col1, col2 = st.columns([2, 1])
                with col1:
                    with st.expander(f"🤖 Find Donors for {e['blood_group']}"):
                        all_donors = get_all_donors()
                        matched = match_donors(all_donors, e["blood_group"], top_n=5)
                        if matched:
                            for i, d in enumerate(matched):
                                avail = "🟢" if d.get("is_available") else "🔴"
                                st.markdown(f"""
                                **#{i+1} {d['name']}** {avail} · <span class="blood-badge">{d['blood_group']}</span>
                                📍 {d.get('city','N/A')} · 📱 {d.get('phone','N/A')} · Score: **{d['ai_score']:.0f}**
                                """, unsafe_allow_html=True)
                        else:
                            st.info("No compatible donors found.")

                with col2:
                    if st.session_state.user_role == "admin":
                        if st.button(f"✅ Resolve", key=f"resolve_{e['id']}", use_container_width=True):
                            resolve_emergency(e["id"])
                            st.success("Emergency resolved!")
                            st.rerun()

                st.markdown("<br>", unsafe_allow_html=True)

    # ─── Post Emergency ───────────────────────────────────────────────────────────
    with tab2:
        st.markdown("### 📢 Post Emergency Blood Request")
        st.markdown("""
        <div style="background:rgba(220,20,60,0.08); border:1px solid rgba(220,20,60,0.25);
                    border-radius:10px; padding:12px; margin-bottom:16px; font-size:0.9rem;
                    color:rgba(232,213,245,0.8);">
            ℹ️ Emergency requests are visible to all donors and get highest priority.
            Only post genuine emergencies. All requests are logged and audited.
        </div>
        """, unsafe_allow_html=True)

        with st.form("emergency_form"):
            c1, c2 = st.columns(2)
            with c1:
                req_name = st.text_input("Patient / Contact Name *", placeholder="Full name")
                req_phone = st.text_input("Contact Phone *", placeholder="+91 XXXXXXXXXX")
                blood_group = st.selectbox("Blood Group Required *", BLOOD_GROUPS)
                units = st.number_input("Units Needed *", 1, 10, 1)
            with c2:
                hospital = st.selectbox("Hospital *", HOSPITALS)
                if hospital == "Other":
                    hospital = st.text_input("Hospital Name", placeholder="Enter hospital name")
                city = st.selectbox("City *", CITIES)
                if city == "Other":
                    city = st.text_input("City Name")

            description = st.text_area("Description / Additional Info",
                                        placeholder="Briefly describe the emergency (patient condition, diagnosis, etc.)",
                                        height=80)

            submitted = st.form_submit_button("🚨 POST EMERGENCY REQUEST", use_container_width=True)
            if submitted:
                if not all([req_name, req_phone, blood_group, hospital, city]):
                    st.error("Please fill in all required fields marked with *")
                elif len(req_phone) < 10:
                    st.error("Please enter a valid phone number.")
                else:
                    eid = create_emergency_request({
                        "requester_name": req_name,
                        "requester_phone": req_phone,
                        "blood_group": blood_group,
                        "units_needed": units,
                        "hospital": hospital,
                        "city": city,
                        "description": description,
                    })
                    if eid:
                        st.success(f"🚨 Emergency posted! ID: `{eid}` — Donors will be notified immediately.")
                        st.balloons()

                        # Auto-show matching donors
                        st.markdown("#### 🤖 Top Compatible Donors Found")
                        all_donors = get_all_donors()
                        matched = match_donors(all_donors, blood_group, top_n=5)
                        if matched:
                            for d in matched:
                                avail = "🟢 Available" if d.get("is_available") else "🔴 Unavailable"
                                st.markdown(f"• **{d['name']}** `{d['blood_group']}` — {d.get('city','N/A')} — 📱 {d.get('phone','N/A')} — {avail}")
                        else:
                            st.warning("No compatible donors currently registered in system.")

                        st.rerun()
                    else:
                        st.error("Failed to post emergency request.")

        # Quick availability check
        st.markdown("### 🩸 Current Blood Availability")
        inv = get_inventory_summary()
        if inv:
            c1, c2, c3, c4 = st.columns(4)
            cols = [c1, c2, c3, c4]
            for i, item in enumerate(inv):
                with cols[i % 4]:
                    label, emoji, level = get_stock_status(item["available"])
                    color = {"critical": "#ff4d6d", "low": "#ffa500", "moderate": "#ffd700", "ok": "#4caf50"}.get(level, "gray")
                    st.markdown(f"""
                    <div style="text-align:center; padding:10px; background:rgba(255,255,255,0.03);
                                border:1px solid rgba(220,20,60,0.2); border-radius:8px; margin-bottom:8px;">
                        <div style="font-weight:800; color:#ff4d6d; font-size:1.1rem;">{item['blood_group']}</div>
                        <div style="font-size:1.4rem; font-weight:700; color:#f5e6ff;">{item['available']}</div>
                        <div style="font-size:0.7rem; color:{color};">{emoji} {label}</div>
                    </div>
                    """, unsafe_allow_html=True)

    # ─── All Records ──────────────────────────────────────────────────────────────
    with tab3:
        st.markdown("### All Emergency Records")
        all_em = get_emergency_requests()
        if not all_em:
            st.info("No emergency records found.")
        else:
            for e in all_em:
                status_color = {"active": "#ff4d6d", "resolved": "#4caf50", "cancelled": "#888"}.get(e["status"], "gray")
                st.markdown(f"""
                <div class="blood-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                        <div>
                            <span class="blood-badge">{e['blood_group']}</span>
                            <strong style="margin-left:10px; color:#f5e6ff;">{e['requester_name']}</strong>
                            <span style="color:rgba(232,213,245,0.6); margin-left:8px;">
                                🏥 {e['hospital']} · 📍 {e.get('city','N/A')} · {e['units_needed']} units
                            </span>
                        </div>
                        <div style="text-align:right; font-size:0.85rem;">
                            <span style="color:{status_color}; font-weight:700;">{e['status'].upper()}</span><br>
                            <span style="color:rgba(232,213,245,0.4);">{e['created_at'][:16]}</span>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)


def _time_since(dt_str):
    try:
        dt = datetime.fromisoformat(dt_str)
        delta = datetime.now() - dt
        if delta.seconds < 3600:
            return f"{delta.seconds // 60}m ago"
        elif delta.days < 1:
            return f"{delta.seconds // 3600}h ago"
        else:
            return f"{delta.days}d ago"
    except:
        return dt_str[:16]
