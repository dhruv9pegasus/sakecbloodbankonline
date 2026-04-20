"""
Landing page with login/register for BloodLink
"""

import streamlit as st
from utils.auth import login
from utils.database import create_user, register_donor, register_patient, get_user_by_credentials


def landing_page():
    # Hero Section
    st.markdown("""
    <div style="text-align:center; padding: 40px 0 20px 0;">
        <div style="font-size:4rem; margin-bottom:10px;">🩸</div>
        <h1 style="font-family:'Space Grotesk',sans-serif; font-size:3rem; font-weight:800;
                   background:linear-gradient(135deg,#ff4d6d,#dc143c,#8b0000);
                   -webkit-background-clip:text; -webkit-text-fill-color:transparent;
                   background-clip:text; margin:0;">
            BloodLink Cloud
        </h1>
        <p style="color:rgba(232,213,245,0.7); font-size:1.1rem; margin-top:10px; max-width:600px; margin:12px auto 0;">
            Next-generation cloud blood bank — connecting donors, patients and hospitals with AI precision
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Stats bar
    col1, col2, col3, col4 = st.columns(4)
    stats = [("15+", "Registered Donors"), ("8+", "Patients Helped"), ("40+", "Units In Stock"), ("4", "Active Emergencies")]
    for col, (val, label) in zip([col1, col2, col3, col4], stats):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{val}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Login / Register tabs
    left, center, right = st.columns([1, 2, 1])
    with center:
        tab_login, tab_register = st.tabs(["🔑 Login", "📋 Register"])

        with tab_login:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("#### Welcome back")
            st.markdown("*Demo accounts: `admin/admin123` | `donor1/donor123` | `patient1/patient123`*")

            username = st.text_input("Username", key="login_user", placeholder="Enter username")
            password = st.text_input("Password", type="password", key="login_pass", placeholder="Enter password")

            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("Login →", use_container_width=True):
                    if username and password:
                        if login(username, password):
                            st.success(f"Welcome, {username}!")
                            st.rerun()
                        else:
                            st.error("Invalid credentials. Please try again.")
                    else:
                        st.warning("Please enter username and password.")

            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("""
            <div style="background:rgba(220,20,60,0.08); border:1px solid rgba(220,20,60,0.2);
                        border-radius:10px; padding:14px; font-size:0.85rem; color:rgba(232,213,245,0.8);">
                <strong>Demo Credentials</strong><br>
                🔧 Admin: <code>admin</code> / <code>admin123</code><br>
                🩸 Donor: <code>donor1</code> / <code>donor123</code><br>
                🏥 Patient: <code>patient1</code> / <code>patient123</code>
            </div>
            """, unsafe_allow_html=True)

        with tab_register:
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("#### Create your account")

            role = st.selectbox("Register as", ["Donor", "Patient"], key="reg_role")
            reg_name = st.text_input("Full Name", key="reg_name")
            reg_user = st.text_input("Username", key="reg_user")
            reg_email = st.text_input("Email", key="reg_email")
            reg_phone = st.text_input("Phone", key="reg_phone")
            reg_pass = st.text_input("Password", type="password", key="reg_pass")
            reg_pass2 = st.text_input("Confirm Password", type="password", key="reg_pass2")

            # Role-specific fields
            blood_group = st.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"], key="reg_bg")
            age = st.number_input("Age", min_value=18, max_value=65, value=25, key="reg_age")
            gender = st.selectbox("Gender", ["Male", "Female", "Other"], key="reg_gender")
            city = st.text_input("City", key="reg_city")

            if role == "Patient":
                hospital = st.text_input("Hospital Name", key="reg_hospital")
                condition = st.text_input("Medical Condition (optional)", key="reg_cond")

            if st.button("Create Account →", use_container_width=True):
                if not all([reg_name, reg_user, reg_pass, city]):
                    st.error("Please fill in all required fields.")
                elif reg_pass != reg_pass2:
                    st.error("Passwords do not match.")
                elif len(reg_pass) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    uid = create_user(reg_user, reg_pass, role.lower(), reg_email, reg_phone)
                    if not uid:
                        st.error("Username already exists. Please choose another.")
                    else:
                        if role == "Donor":
                            register_donor({
                                "name": reg_name, "blood_group": blood_group,
                                "age": age, "gender": gender, "phone": reg_phone,
                                "email": reg_email, "address": "", "city": city,
                                "state": "", "pincode": "",
                            }, user_id=uid)
                        else:
                            register_patient({
                                "name": reg_name, "blood_group": blood_group,
                                "age": age, "gender": gender, "phone": reg_phone,
                                "email": reg_email, "address": "", "city": city,
                                "hospital": hospital if role == "Patient" else "",
                                "doctor_name": "",
                                "medical_condition": condition if role == "Patient" else "",
                            }, user_id=uid)
                        st.success("Account created! Please log in.")

    # Features section
    st.markdown("<br><hr>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align:center;'>Why BloodLink?</h3>", unsafe_allow_html=True)
    f1, f2, f3 = st.columns(3)
    features = [
        ("🤖", "AI Donor Matching", "Intelligent scoring algorithm matches patients with best-compatible donors instantly."),
        ("📊", "Demand Prediction", "ML-powered forecasting predicts future blood demand to prevent shortages."),
        ("🚨", "Emergency Alerts", "Real-time emergency broadcasts reach available donors within seconds."),
    ]
    for col, (icon, title, desc) in zip([f1, f2, f3], features):
        with col:
            st.markdown(f"""
            <div class="blood-card" style="text-align:center;">
                <div style="font-size:2.5rem;">{icon}</div>
                <h4 style="color:#ff4d6d; margin:10px 0 6px 0;">{title}</h4>
                <p style="color:rgba(232,213,245,0.7); font-size:0.9rem;">{desc}</p>
            </div>
            """, unsafe_allow_html=True)
