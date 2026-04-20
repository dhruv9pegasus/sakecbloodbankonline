"""
Admin Dashboard Module
"""

import streamlit as st
import pandas as pd
from datetime import date
from utils.database import (
    get_all_donors, get_all_patients, get_all_requests, get_inventory_summary,
    get_active_emergencies_count, get_pending_requests_count, get_available_donors_count,
    get_total_available_units, get_all_users, toggle_user_status, update_request_status,
    get_expiring_stock, add_blood_stock, get_inventory, delete_inventory_item,
    get_emergency_requests, resolve_emergency, get_all_requests
)
from utils.ai_utils import get_stock_status


def admin_dashboard():
    st.markdown('<div class="section-header">🏠 Admin Dashboard</div>', unsafe_allow_html=True)
    st.markdown(f"*{date.today().strftime('%A, %d %B %Y')}*")

    # ─── KPI Cards ───────────────────────────────────────────────────────────────
    k1, k2, k3, k4, k5 = st.columns(5)
    kpis = [
        ("🩸", get_total_available_units(), "Units Available", ""),
        ("👥", get_available_donors_count(), "Active Donors", ""),
        ("🏥", len(get_all_patients()), "Patients Reg.", ""),
        ("📋", get_pending_requests_count(), "Pending Requests", "status-low"),
        ("🚨", get_active_emergencies_count(), "Emergencies", "status-critical"),
    ]
    for col, (icon, val, label, cls) in zip([k1, k2, k3, k4, k5], kpis):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:1.5rem;">{icon}</div>
                <div class="metric-value {cls}">{val}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ─── Tabs ────────────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Overview", "👥 Users", "📋 Requests", "🚨 Emergency", "⚠️ Expiry Alerts"
    ])

    # ─── Overview Tab ────────────────────────────────────────────────────────────
    with tab1:
        st.markdown("### Blood Inventory Summary")
        inv_summary = get_inventory_summary()
        if inv_summary:
            df = pd.DataFrame(inv_summary)
            df.columns = ["Blood Group", "Available Units", "Reserved", "Expired", "Total Entries"]
            df["Status"] = df["Available Units"].apply(lambda u: get_stock_status(u)[0])
            df["Level"] = df["Available Units"].apply(lambda u: get_stock_status(u)[1])
            st.dataframe(df, use_container_width=True, hide_index=True)

        st.markdown("### Inventory by Blood Group")
        if inv_summary:
            groups = [r["blood_group"] for r in inv_summary]
            avail = [r["available"] for r in inv_summary]
            reserved = [r["reserved"] for r in inv_summary]

            # Simple bar visualization using HTML
            max_val = max(avail + reserved + [1])
            bars_html = '<div style="display:flex; flex-direction:column; gap:6px; margin-top:10px;">'
            for g, a, res in zip(groups, avail, reserved):
                width_a = int((a / max_val) * 100)
                width_r = int((res / max_val) * 100)
                status_label, emoji, _ = get_stock_status(a)
                bars_html += f"""
                <div style="display:flex; align-items:center; gap:10px;">
                    <div style="width:50px; font-weight:700; color:#ff4d6d; font-family:'Space Grotesk',sans-serif;">{g}</div>
                    <div style="flex:1; background:rgba(255,255,255,0.05); border-radius:4px; height:28px; position:relative; overflow:hidden;">
                        <div style="position:absolute; left:0; top:0; height:100%; width:{width_a}%;
                                    background:linear-gradient(90deg,#dc143c,#ff4d6d); border-radius:4px;
                                    transition: width 0.3s ease;"></div>
                        <div style="position:absolute; left:{width_a}%; top:0; height:100%; width:{width_r}%;
                                    background:rgba(255,165,0,0.5); border-radius:0 4px 4px 0;"></div>
                        <span style="position:absolute; left:8px; top:4px; font-size:0.8rem; color:white; font-weight:600;">
                            {a} avail {f'| {res} reserved' if res > 0 else ''}
                        </span>
                    </div>
                    <div style="width:120px; font-size:0.8rem; color:rgba(232,213,245,0.7);">{emoji} {status_label}</div>
                </div>"""
            bars_html += "</div>"
            st.markdown(bars_html, unsafe_allow_html=True)

    # ─── Users Tab ───────────────────────────────────────────────────────────────
    with tab2:
        st.markdown("### User Management")
        users = get_all_users()
        if users:
            for u in users:
                role_color = {"admin": "#ff4d6d", "donor": "#4caf50", "patient": "#2196f3"}.get(u["role"], "gray")
                status_text = "Active" if u["is_active"] else "Inactive"
                status_color = "#4caf50" if u["is_active"] else "#888"
                col1, col2, col3, col4, col5 = st.columns([2, 1.5, 2, 1, 1])
                with col1:
                    st.markdown(f"**{u['username']}**")
                    st.caption(u.get("email") or "No email")
                with col2:
                    st.markdown(f'<span style="color:{role_color}; font-weight:600; text-transform:uppercase; font-size:0.8rem;">{u["role"]}</span>', unsafe_allow_html=True)
                with col3:
                    st.caption(f"📅 {u['created_at'][:10]}")
                with col4:
                    st.markdown(f'<span style="color:{status_color};">{status_text}</span>', unsafe_allow_html=True)
                with col5:
                    if u["username"] != "admin":
                        if st.button("Toggle", key=f"tog_{u['id']}", use_container_width=True):
                            toggle_user_status(u["id"])
                            st.rerun()
                st.divider()

    # ─── Requests Tab ────────────────────────────────────────────────────────────
    with tab3:
        st.markdown("### Blood Requests")
        requests = get_all_requests()
        if not requests:
            st.info("No blood requests found.")
        else:
            for req in requests:
                priority_color = {"critical": "#ff4d6d", "urgent": "#ff8c00", "normal": "#4caf50"}.get(req["priority"], "gray")
                status_color = {"pending": "#ffa500", "approved": "#4caf50", "fulfilled": "#2196f3", "cancelled": "#888"}.get(req["status"], "gray")
                with st.expander(f"🩸 {req['blood_group']} — {req['units_required']} units | {req.get('patient_name','Unknown')} | {req['priority'].upper()} | {req['status'].upper()}"):
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        st.markdown(f"**Blood Group:** `{req['blood_group']}`")
                        st.markdown(f"**Units Required:** {req['units_required']}")
                        st.markdown(f"**Priority:** <span style='color:{priority_color};'>{req['priority'].upper()}</span>", unsafe_allow_html=True)
                    with c2:
                        st.markdown(f"**Hospital:** {req.get('hospital','N/A')}")
                        st.markdown(f"**Reason:** {req.get('reason','N/A')}")
                        st.markdown(f"**Required By:** {req.get('required_by_date','N/A')}")
                    with c3:
                        st.markdown(f"**Status:** <span style='color:{status_color};'>{req['status'].upper()}</span>", unsafe_allow_html=True)
                        st.markdown(f"**Created:** {req['created_at'][:10]}")

                    if req["status"] == "pending":
                        bc1, bc2, bc3 = st.columns(3)
                        with bc1:
                            if st.button("✅ Approve", key=f"app_{req['id']}"):
                                update_request_status(req["id"], "approved")
                                st.success("Request approved!")
                                st.rerun()
                        with bc2:
                            if st.button("✔️ Mark Fulfilled", key=f"ful_{req['id']}"):
                                update_request_status(req["id"], "fulfilled")
                                st.success("Request fulfilled!")
                                st.rerun()
                        with bc3:
                            if st.button("❌ Cancel", key=f"can_{req['id']}"):
                                update_request_status(req["id"], "cancelled")
                                st.rerun()

    # ─── Emergency Tab ───────────────────────────────────────────────────────────
    with tab4:
        st.markdown("### Emergency Requests")
        emergencies = get_emergency_requests()
        active = [e for e in emergencies if e["status"] == "active"]
        resolved = [e for e in emergencies if e["status"] != "active"]

        if active:
            st.markdown(f'<div class="emergency-alert">🚨 <strong>{len(active)} ACTIVE EMERGENCIES</strong> requiring immediate attention!</div>', unsafe_allow_html=True)
            for e in active:
                with st.expander(f"🚨 {e['blood_group']} URGENT — {e['hospital']} | {e['city']}"):
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown(f"**Patient:** {e['requester_name']}")
                        st.markdown(f"**Phone:** {e['requester_phone']}")
                        st.markdown(f"**Blood Group:** `{e['blood_group']}`")
                        st.markdown(f"**Units Needed:** {e['units_needed']}")
                    with c2:
                        st.markdown(f"**Hospital:** {e['hospital']}")
                        st.markdown(f"**City:** {e['city']}")
                        st.markdown(f"**Description:** {e.get('description','')}")
                        st.markdown(f"**Raised:** {e['created_at'][:16]}")
                    if st.button("✅ Mark Resolved", key=f"res_em_{e['id']}"):
                        resolve_emergency(e["id"])
                        st.success("Emergency resolved!")
                        st.rerun()
        else:
            st.success("✅ No active emergencies right now.")

        if resolved:
            st.markdown("#### Resolved Emergencies")
            for e in resolved[:5]:
                st.markdown(f"✔️ **{e['blood_group']}** — {e['hospital']} — {e['created_at'][:10]}")

    # ─── Expiry Alerts Tab ───────────────────────────────────────────────────────
    with tab5:
        st.markdown("### ⚠️ Blood Expiry Alerts")
        expiring_7 = get_expiring_stock(7)
        expiring_14 = get_expiring_stock(14)
        expiring_soon = [x for x in expiring_14 if x not in expiring_7]

        if expiring_7:
            st.error(f"🔴 **{len(expiring_7)} batches** expiring within 7 days!")
            exp_df = pd.DataFrame(expiring_7)
            st.dataframe(
                exp_df[["id", "blood_group", "quantity_units", "expiry_date", "storage_location"]],
                use_container_width=True, hide_index=True
            )
        if expiring_soon:
            st.warning(f"🟠 **{len(expiring_soon)} batches** expiring within 8-14 days.")
        if not expiring_7 and not expiring_soon:
            st.success("✅ No urgent expiry alerts.")
