"""
Cloud-Based Online Blood Bank Management System — BloodLink Cloud
Main Application Entry Point
"""

import streamlit as st
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from utils.database import init_db
from utils.auth import check_auth, logout
from modules.admin import admin_dashboard
from modules.donor import donor_dashboard
from modules.patient import patient_dashboard
from modules.inventory import inventory_page
from modules.emergency import emergency_page
from modules.analytics import analytics_dashboard
from modules.landing import landing_page
from modules.booking import booking_page
from modules.notifications import notifications_page, get_unread_count
from modules.reports_export import reports_export_page

# ─── Page Config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BloodLink Cloud",
    page_icon="🩸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;0,700;1,400&family=Space+Grotesk:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }

    .stApp {
        background: linear-gradient(135deg, #0a0a0f 0%, #12001a 50%, #0d0018 100%);
        min-height: 100vh;
    }

    [data-testid="stSidebar"] {
        background: rgba(15, 0, 22, 0.97) !important;
        border-right: 1px solid rgba(220, 20, 60, 0.18);
    }
    [data-testid="stSidebar"] * { color: #e8d5f5 !important; }
    
    /* Ensure sidebar toggle button is visible and functional */
    [data-testid="collapsedControl"] {
        display: block !important;
        visibility: visible !important;
        opacity: 1 !important;
        color: #ff4d6d !important;
    }
    
    /* Keep sidebar visible when expanded */
    [data-testid="stSidebar"][aria-expanded="true"] {
        transform: none !important;
        visibility: visible !important;
    }
    
    /* Ensure sidebar content remains visible */
    [data-testid="stSidebar"] > div {
        visibility: visible !important;
        opacity: 1 !important;
    }

    .blood-card {
        background: rgba(255,255,255,0.025);
        border: 1px solid rgba(220, 20, 60, 0.22);
        border-radius: 14px;
        padding: 22px;
        margin: 8px 0;
        transition: all 0.25s ease;
    }
    .blood-card:hover {
        border-color: rgba(220, 20, 60, 0.55);
        background: rgba(220, 20, 60, 0.04);
        transform: translateY(-2px);
        box-shadow: 0 8px 32px rgba(220, 20, 60, 0.13);
    }

    .metric-card {
        background: linear-gradient(135deg, rgba(220,20,60,0.09), rgba(139,0,0,0.13));
        border: 1px solid rgba(220,20,60,0.28);
        border-radius: 12px;
        padding: 18px;
        text-align: center;
    }
    .metric-value {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 2.4rem;
        font-weight: 800;
        color: #ff4d6d;
        line-height: 1;
    }
    .metric-label {
        font-size: 0.78rem;
        color: rgba(232,213,245,0.6);
        margin-top: 5px;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    .blood-badge {
        display: inline-block;
        background: linear-gradient(135deg, #dc143c, #8b0000);
        color: white;
        font-family: 'Space Grotesk', sans-serif;
        font-weight: 700;
        font-size: 1rem;
        padding: 4px 12px;
        border-radius: 7px;
        letter-spacing: 0.5px;
    }

    .emergency-alert {
        background: linear-gradient(135deg, rgba(255,0,0,0.09), rgba(139,0,0,0.16));
        border: 1px solid rgba(255,0,0,0.42);
        border-left: 4px solid #ff0000;
        border-radius: 8px;
        padding: 14px 18px;
        margin: 8px 0;
        animation: pulse-border 2.2s infinite;
    }
    @keyframes pulse-border {
        0%, 100% { border-left-color: #ff0000; }
        50%       { border-left-color: #ff6666; }
    }

    .stButton > button {
        background: linear-gradient(135deg, #dc143c, #8b0000) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-family: 'DM Sans', sans-serif !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 18px rgba(220,20,60,0.38) !important;
        opacity: 0.92 !important;
    }

    .section-header {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.45rem;
        font-weight: 700;
        color: #f5e6ff;
        border-bottom: 2px solid rgba(220,20,60,0.38);
        padding-bottom: 7px;
        margin: 16px 0 14px 0;
    }

    .logo-text {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 1.7rem;
        font-weight: 800;
        background: linear-gradient(135deg, #ff4d6d, #dc143c);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }

    .stTabs [data-baseweb="tab-list"] {
        background: rgba(20,0,30,0.75);
        border-radius: 10px;
        padding: 4px;
        gap: 3px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        color: rgba(232,213,245,0.65) !important;
        font-weight: 500;
        font-size: 0.88rem;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #dc143c, #8b0000) !important;
        color: white !important;
    }

    .stTextInput > div > div > input,
    .stSelectbox > div > div,
    .stNumberInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: rgba(255,255,255,0.04) !important;
        border: 1px solid rgba(220,20,60,0.22) !important;
        border-radius: 8px !important;
        color: #e8d5f5 !important;
    }

    .stDataFrame { border: 1px solid rgba(220,20,60,0.18); border-radius: 10px; overflow: hidden; }
    h1, h2, h3, h4 { color: #f5e6ff !important; }
    hr { border-color: rgba(220,20,60,0.18) !important; }
    ::-webkit-scrollbar { width: 5px; }
    ::-webkit-scrollbar-thumb { background: rgba(220,20,60,0.35); border-radius: 3px; }
    #MainMenu, footer, header { visibility: hidden; }
    .stDeployButton { display: none; }
</style>
""", unsafe_allow_html=True)

# ─── Init DB ────────────────────────────────────────────────────────────────────
init_db()

# ─── Session State Defaults ─────────────────────────────────────────────────────
for key, val in {
    "logged_in": False,
    "user_role": None,
    "user_id": None,
    "username": None,
    "current_page": "landing",
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ─── Navigation Config ──────────────────────────────────────────────────────────
NAV_PAGES = {
    "admin": [
        ("🏠", "Dashboard",    "admin"),
        ("🩸", "Inventory",    "inventory"),
        ("📅", "Bookings",     "booking"),
        ("🚨", "Emergency",    "emergency"),
        ("📊", "Analytics",    "analytics"),
        ("👥", "Donors",       "donor_mgmt"),
        ("🏥", "Patients",     "patient_mgmt"),
        ("📤", "Export Reports","reports"),
        ("🔔", "Notifications","notifications"),
    ],
    "donor": [
        ("🏠", "My Profile",   "donor"),
        ("🩸", "Inventory",    "inventory"),
        ("📅", "Bookings",     "booking"),
        ("🚨", "Emergencies",  "emergency"),
        ("📊", "Analytics",    "analytics"),
        ("🔔", "Notifications","notifications"),
    ],
    "patient": [
        ("🏠", "My Profile",   "patient"),
        ("🩸", "Blood Search", "inventory"),
        ("📅", "My Bookings",  "booking"),
        ("🚨", "Emergency",    "emergency"),
        ("📊", "Analytics",    "analytics"),
        ("🔔", "Notifications","notifications"),
    ],
}


def sidebar_nav():
    with st.sidebar:
        st.markdown('<div class="logo-text">🩸 BloodLink</div>', unsafe_allow_html=True)
        st.markdown(
            "<span style='color:rgba(232,213,245,0.4); font-size:0.78rem;'>Cloud Blood Bank System</span>",
            unsafe_allow_html=True
        )
        st.markdown("---")

        role    = st.session_state.user_role
        username = st.session_state.username
        user_id = st.session_state.user_id

        role_color = {"admin": "#ff4d6d", "donor": "#4caf50", "patient": "#2196f3"}.get(role, "#aaa")
        st.markdown(f"""
        <div style="background:rgba(255,255,255,0.03); border:1px solid rgba(220,20,60,0.16);
                    border-radius:10px; padding:11px 14px; margin-bottom:10px;">
            <div style="font-weight:700; color:#f5e6ff;">👤 {username}</div>
            <div style="margin-top:5px;">
                <span style="background:{role_color}22; color:{role_color};
                             border:1px solid {role_color}44; padding:2px 9px;
                             border-radius:999px; font-size:0.72rem; font-weight:700;
                             text-transform:uppercase; letter-spacing:0.5px;">{role}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        unread = get_unread_count(user_id) if user_id else 0

        for icon, label, page in NAV_PAGES.get(role, []):
            is_active = st.session_state.current_page == page
            badge = f"  [{unread}]" if page == "notifications" and unread > 0 else ""
            arrow = "▶ " if is_active else "    "
            btn_label = f"{arrow}{icon} {label}{badge}"

            if st.button(btn_label, key=f"nav_{page}", use_container_width=True):
                st.session_state.current_page = page
                st.rerun()

        st.markdown("---")

        from utils.database import get_total_available_units, get_active_emergencies_count
        total_u = get_total_available_units()
        active_e = get_active_emergencies_count()
        em_color = "#ff4d6d" if active_e > 0 else "rgba(232,213,245,0.65)"
        st.markdown(f"""
        <div style="font-size:0.78rem; color:rgba(232,213,245,0.4); line-height:2;">
            🩸 <b style="color:rgba(232,213,245,0.65);">{total_u}</b> units available<br>
            🚨 <b style="color:{em_color};">{active_e}</b> active emergencies
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")
        if st.button("🚪 Logout", use_container_width=True):
            logout()
            st.rerun()


def route():
    page = st.session_state.current_page
    role = st.session_state.user_role

    PAGE_MAP = {
        "admin":         admin_dashboard,
        "donor":         donor_dashboard,
        "donor_mgmt":    donor_dashboard,
        "patient":       patient_dashboard,
        "patient_mgmt":  patient_dashboard,
        "inventory":     inventory_page,
        "emergency":     emergency_page,
        "analytics":     analytics_dashboard,
        "booking":       booking_page,
        "notifications": notifications_page,
        "reports":       reports_export_page,
    }

    fn = PAGE_MAP.get(page)
    if fn:
        fn()
    else:
        role_home = {"admin": admin_dashboard, "donor": donor_dashboard, "patient": patient_dashboard}
        role_home.get(role, landing_page)()


def main():
    if not st.session_state.logged_in:
        landing_page()
        return
    sidebar_nav()
    route()


if __name__ == "__main__":
    main()
