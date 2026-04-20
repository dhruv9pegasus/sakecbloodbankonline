"""
Blood Inventory Module — Full CRUD + expiry tracking
"""

import streamlit as st
import pandas as pd
from datetime import date, timedelta
from utils.database import (
    get_inventory, get_inventory_summary, add_blood_stock,
    update_inventory_item, delete_inventory_item, get_expiring_stock,
    get_all_donors
)
from utils.ai_utils import get_stock_status


BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]
STORAGE_LOCS = ["Refrigerator A", "Refrigerator B", "Cold Storage 1", "Cold Storage 2", "Emergency Reserve"]


def inventory_page():
    st.markdown('<div class="section-header">🩸 Blood Inventory Management</div>', unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📊 Stock Overview", "➕ Add Stock", "📋 All Records"])

    # ─── Stock Overview ───────────────────────────────────────────────────────────
    with tab1:
        summary = get_inventory_summary()

        # Summary grid
        if summary:
            st.markdown("### Blood Group Summary")
            row1 = summary[:4]
            row2 = summary[4:]

            for row in [row1, row2]:
                cols = st.columns(len(row))
                for col, item in zip(cols, row):
                    avail = item["available"]
                    label, emoji, level = get_stock_status(avail)
                    level_color = {
                        "critical": "rgba(220,20,60,0.2)",
                        "low": "rgba(255,165,0,0.15)",
                        "moderate": "rgba(255,215,0,0.1)",
                        "ok": "rgba(76,175,80,0.1)"
                    }.get(level, "rgba(255,255,255,0.05)")
                    border_color = {
                        "critical": "#dc143c",
                        "low": "#ffa500",
                        "moderate": "#ffd700",
                        "ok": "#4caf50"
                    }.get(level, "rgba(220,20,60,0.2)")

                    with col:
                        st.markdown(f"""
                        <div style="background:{level_color}; border:1px solid {border_color};
                                    border-radius:12px; padding:16px; text-align:center;">
                            <div style="font-family:'Space Grotesk',sans-serif; font-size:1.4rem;
                                        font-weight:800; color:#ff4d6d;">{item['blood_group']}</div>
                            <div style="font-size:2rem; font-weight:700; color:#f5e6ff; line-height:1;">
                                {avail}
                            </div>
                            <div style="font-size:0.75rem; color:rgba(232,213,245,0.5); text-transform:uppercase;
                                        letter-spacing:1px;">Available Units</div>
                            <div style="margin-top:6px; font-size:0.8rem;">{emoji} {label}</div>
                            {f'<div style="font-size:0.75rem; color:rgba(255,165,0,0.8);">+{item["reserved"]} reserved</div>' if item["reserved"] > 0 else ''}
                        </div>
                        """, unsafe_allow_html=True)

        # Expiry Alerts
        st.markdown("<br>", unsafe_allow_html=True)
        expiring = get_expiring_stock(7)
        if expiring:
            st.markdown(f'<div class="emergency-alert">⚠️ <strong>{len(expiring)} batches</strong> expiring within 7 days!</div>', unsafe_allow_html=True)
            exp_df = pd.DataFrame(expiring)[["id", "blood_group", "quantity_units", "expiry_date", "storage_location"]]
            exp_df.columns = ["ID", "Blood Group", "Units", "Expiry Date", "Storage"]
            st.dataframe(exp_df, use_container_width=True, hide_index=True)
        else:
            st.success("✅ No batches expiring within 7 days.")

    # ─── Add Stock ────────────────────────────────────────────────────────────────
    with tab2:
        if st.session_state.user_role != "admin":
            st.warning("⚠️ Only admins can add blood stock.")
            return

        st.markdown("### Add New Blood Stock")
        donors = get_all_donors()
        donor_options = {f"{d['name']} ({d['blood_group']}) - {d['city']}": d["id"] for d in donors}

        with st.form("add_stock_form"):
            c1, c2 = st.columns(2)
            with c1:
                bg = st.selectbox("Blood Group *", BLOOD_GROUPS)
                qty = st.number_input("Quantity (Units) *", 1, 50, 1)
                storage = st.selectbox("Storage Location *", STORAGE_LOCS)
                collection_date = st.date_input("Collection Date", value=date.today())
            with c2:
                expiry_date = st.date_input("Expiry Date *",
                                             value=date.today() + timedelta(days=35),
                                             min_value=date.today())
                donor_choice = st.selectbox("Associated Donor (optional)",
                                             ["None"] + list(donor_options.keys()))
                notes = st.text_area("Notes", height=80)

            submitted = st.form_submit_button("➕ Add to Inventory")
            if submitted:
                if expiry_date <= collection_date:
                    st.error("Expiry date must be after collection date.")
                else:
                    donor_id = donor_options.get(donor_choice) if donor_choice != "None" else None
                    result = add_blood_stock({
                        "blood_group": bg,
                        "quantity_units": qty,
                        "storage_location": storage,
                        "collection_date": collection_date.isoformat(),
                        "expiry_date": expiry_date.isoformat(),
                        "donor_id": donor_id,
                        "added_by": st.session_state.user_id,
                        "notes": notes,
                    })
                    if result:
                        st.success(f"✅ Added {qty} units of {bg} blood to inventory!")
                        st.rerun()
                    else:
                        st.error("Failed to add stock.")

    # ─── All Records ──────────────────────────────────────────────────────────────
    with tab3:
        st.markdown("### All Inventory Records")

        # Filters
        c1, c2, c3 = st.columns(3)
        with c1:
            filter_bg = st.selectbox("Blood Group", ["All"] + BLOOD_GROUPS, key="inv_filter_bg")
        with c2:
            filter_status = st.selectbox("Status", ["All", "available", "reserved", "expired", "used"], key="inv_filter_st")
        with c3:
            filter_storage = st.selectbox("Storage", ["All"] + STORAGE_LOCS, key="inv_filter_stor")

        records = get_inventory()
        if filter_bg != "All":
            records = [r for r in records if r["blood_group"] == filter_bg]
        if filter_status != "All":
            records = [r for r in records if r["status"] == filter_status]
        if filter_storage != "All":
            records = [r for r in records if r.get("storage_location") == filter_storage]

        st.markdown(f"*{len(records)} records found*")

        if not records:
            st.info("No records match the filters.")
        else:
            for rec in records:
                exp_date = rec.get("expiry_date", "")
                days_to_exp = (date.fromisoformat(exp_date) - date.today()).days if exp_date else 999

                if days_to_exp < 0:
                    exp_color = "#888"
                    exp_text = f"Expired {abs(days_to_exp)}d ago"
                elif days_to_exp <= 7:
                    exp_color = "#ff4d6d"
                    exp_text = f"⚠️ Expires in {days_to_exp}d"
                elif days_to_exp <= 14:
                    exp_color = "#ffa500"
                    exp_text = f"Expires in {days_to_exp}d"
                else:
                    exp_color = "#4caf50"
                    exp_text = f"Expires {exp_date}"

                status_color = {
                    "available": "#4caf50", "reserved": "#2196f3",
                    "expired": "#888", "used": "#9c27b0"
                }.get(rec["status"], "gray")

                with st.expander(
                    f"{rec['blood_group']} | {rec['quantity_units']} units | {rec['status'].upper()} | {rec.get('storage_location','?')} | {exp_text}"
                ):
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        st.markdown(f"**ID:** `{rec['id']}`")
                        st.markdown(f"**Blood Group:** <span class='blood-badge'>{rec['blood_group']}</span>", unsafe_allow_html=True)
                        st.markdown(f"**Units:** {rec['quantity_units']}")
                        st.markdown(f"**Status:** <span style='color:{status_color};'>{rec['status'].upper()}</span>", unsafe_allow_html=True)
                    with c2:
                        st.markdown(f"**Storage:** {rec.get('storage_location','N/A')}")
                        st.markdown(f"**Collection:** {rec.get('collection_date','N/A')}")
                        st.markdown(f"**Expiry:** <span style='color:{exp_color};'>{exp_text}</span>", unsafe_allow_html=True)
                        st.markdown(f"**Donor:** {rec.get('donor_name','N/A')}")
                    with c3:
                        st.markdown(f"**Added:** {rec['created_at'][:10]}")
                        if rec.get("notes"):
                            st.markdown(f"**Notes:** {rec['notes']}")

                    if st.session_state.user_role == "admin":
                        bc1, bc2 = st.columns(2)
                        with bc1:
                            new_status = st.selectbox("Change Status",
                                                       ["available", "reserved", "expired", "used"],
                                                       index=["available", "reserved", "expired", "used"].index(rec["status"]),
                                                       key=f"status_{rec['id']}")
                            if st.button("Update Status", key=f"upd_{rec['id']}"):
                                update_inventory_item(rec["id"], {"status": new_status})
                                st.success("Updated!")
                                st.rerun()
                        with bc2:
                            st.markdown("<br>", unsafe_allow_html=True)
                            if st.button("🗑️ Delete Record", key=f"del_{rec['id']}"):
                                delete_inventory_item(rec["id"])
                                st.warning("Record deleted.")
                                st.rerun()
