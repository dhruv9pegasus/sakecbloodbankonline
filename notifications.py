"""
Notifications Panel — System-wide alerts, expiry warnings, emergency broadcasts
"""

import streamlit as st
from datetime import date, timedelta
from utils.database import (
    get_notifications, mark_notifications_read, add_notification,
    get_expiring_stock, get_active_emergencies_count, get_pending_requests_count,
    get_conn, generate_id
)


def get_unread_count(user_id):
    conn = get_conn()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM notifications WHERE recipient_id=? AND is_read=0", (user_id,)
    ).fetchone()
    conn.close()
    return row["cnt"] if row else 0


def auto_generate_notifications():
    """Auto-generate system notifications for expiry, low stock, emergencies."""
    expiring = get_expiring_stock(5)
    for item in expiring[:3]:
        exp_date = item.get("expiry_date", "")
        try:
            days = (date.fromisoformat(exp_date) - date.today()).days
        except:
            days = 0
        add_notification(
            None, "admin",
            f"⚠️ Blood Expiry Alert — {item['blood_group']}",
            f"{item['quantity_units']} unit(s) of {item['blood_group']} "
            f"in {item.get('storage_location','storage')} expire in {days} day(s) (ID: {item['id']}).",
            "expiry"
        )


def notifications_page():
    st.markdown('<div class="section-header">🔔 Notifications</div>', unsafe_allow_html=True)

    user_id = st.session_state.user_id
    role = st.session_state.user_role

    # Auto-generate system alerts for admin
    if role == "admin":
        col_a, col_b = st.columns([3, 1])
        with col_a:
            st.markdown("*System notifications, alerts and broadcasts*")
        with col_b:
            if st.button("⚡ Generate System Alerts"):
                auto_generate_notifications()
                st.success("System alerts generated!")
                st.rerun()

    # Mark all read button
    unread = get_unread_count(user_id)
    c1, c2 = st.columns([3, 1])
    with c1:
        st.markdown(f"**{unread} unread notification(s)**")
    with c2:
        if unread > 0:
            if st.button("✅ Mark All Read"):
                mark_notifications_read(user_id)
                st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)

    # Notification type filter
    filter_type = st.selectbox(
        "Filter by Type",
        ["All", "emergency", "expiry", "warning", "info"],
        key="notif_filter"
    )

    notifs = get_notifications(recipient_id=user_id)
    if filter_type != "All":
        notifs = [n for n in notifs if n.get("type") == filter_type]

    if not notifs:
        st.markdown("""
        <div style="text-align:center; padding:60px 20px; color:rgba(232,213,245,0.3);">
            <div style="font-size:3.5rem; margin-bottom:12px;">🔔</div>
            <div style="font-size:1.1rem;">No notifications yet</div>
        </div>
        """, unsafe_allow_html=True)
        return

    type_icons = {"emergency": "🚨", "expiry": "⚠️", "warning": "⚠️", "info": "ℹ️"}
    type_colors = {
        "emergency": ("#ff4d6d", "rgba(220,20,60,0.12)", "rgba(220,20,60,0.4)"),
        "expiry":    ("#ffa500", "rgba(255,165,0,0.1)",  "rgba(255,165,0,0.35)"),
        "warning":   ("#ffd700", "rgba(255,215,0,0.08)", "rgba(255,215,0,0.3)"),
        "info":      ("#2196f3", "rgba(33,150,243,0.08)", "rgba(33,150,243,0.3)"),
    }

    for n in notifs:
        ntype = n.get("type", "info")
        icon = type_icons.get(ntype, "ℹ️")
        text_color, bg, border = type_colors.get(ntype, ("#aaa", "rgba(255,255,255,0.03)", "rgba(255,255,255,0.1)"))
        is_read = n.get("is_read", 0)
        unread_dot = "" if is_read else f'<span style="display:inline-block;width:8px;height:8px;background:#ff4d6d;border-radius:50%;margin-left:6px;vertical-align:middle;"></span>'
        opacity = "0.6" if is_read else "1"

        st.markdown(f"""
        <div style="background:{bg}; border:1px solid {border}; border-left:3px solid {text_color};
                    border-radius:10px; padding:14px 18px; margin-bottom:10px; opacity:{opacity};
                    transition: opacity 0.3s ease;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                <div style="flex:1;">
                    <div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">
                        <span style="font-size:1rem;">{icon}</span>
                        <strong style="color:#f5e6ff; font-size:0.95rem;">{n['title']}</strong>
                        {unread_dot}
                    </div>
                    <div style="color:rgba(232,213,245,0.75); font-size:0.87rem; line-height:1.5;">
                        {n['message']}
                    </div>
                </div>
                <div style="text-align:right; min-width:100px;">
                    <div style="color:rgba(232,213,245,0.35); font-size:0.75rem;">
                        {n['created_at'][:16]}
                    </div>
                    <div style="color:{text_color}; font-size:0.7rem; text-transform:uppercase;
                                letter-spacing:0.5px; margin-top:4px; font-weight:600;">
                        {ntype}
                    </div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Admin broadcast panel
    if role == "admin":
        st.markdown("---")
        st.markdown("### 📢 Broadcast Notification")
        with st.form("broadcast_form"):
            bcast_title = st.text_input("Title", placeholder="e.g. Urgent: O- Blood Needed")
            bcast_msg = st.text_area("Message", height=80, placeholder="Enter broadcast message...")
            bcast_type = st.selectbox("Type", ["info", "warning", "emergency"])
            bcast_role = st.selectbox("Send to", ["All Donors", "All Patients", "All Users"])

            if st.form_submit_button("📢 Send Broadcast"):
                if bcast_title and bcast_msg:
                    # Add a general notification (null recipient = global)
                    from utils.database import get_all_donors, get_all_patients
                    recipients = []
                    if "Donor" in bcast_role or "All" in bcast_role:
                        donors = get_all_donors()
                        recipients += [(d.get("user_id"), "donor") for d in donors if d.get("user_id")]
                    if "Patient" in bcast_role or "All" in bcast_role:
                        patients = get_all_patients()
                        recipients += [(p.get("user_id"), "patient") for p in patients if p.get("user_id")]

                    for uid, urole in set(recipients):
                        add_notification(uid, urole, bcast_title, bcast_msg, bcast_type)

                    st.success(f"✅ Broadcast sent to {len(set(recipients))} users!")
                    st.rerun()
                else:
                    st.error("Please provide both title and message.")
