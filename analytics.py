"""
Analytics Dashboard — Charts, Demand Prediction, System Reports
"""

import streamlit as st
import pandas as pd
from datetime import date, datetime
from utils.database import (
    get_inventory_summary, get_all_donors, get_all_patients,
    get_all_requests, get_emergency_requests, get_demand_history,
    get_donation_stats, get_expiring_stock, get_total_available_units,
    get_pending_requests_count, get_active_emergencies_count, get_available_donors_count
)
from utils.ai_utils import predict_blood_demand, get_stock_status


BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]

STATUS_COLORS = {
    "pending":   "#ffa500",
    "approved":  "#4caf50",
    "fulfilled": "#2196f3",
    "cancelled": "#888888",
}

LEVEL_COLORS = {
    "critical": "#ff4d6d",
    "low":      "#ffa500",
    "moderate": "#ffd700",
    "ok":       "#4caf50",
}


def analytics_dashboard():
    st.markdown('<div class="section-header">📊 Analytics & Reports</div>', unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs([
        "📈 Overview", "🤖 Demand Prediction", "🗺️ Donor Map", "📋 Reports"
    ])

    with tab1:
        _overview_section()
    with tab2:
        _demand_prediction_section()
    with tab3:
        _donor_map_section()
    with tab4:
        _reports_section()


# ─── Overview ────────────────────────────────────────────────────────────────

def _overview_section():
    st.markdown("### System Overview")

    k1, k2, k3, k4 = st.columns(4)
    total_units = get_total_available_units()
    donors      = get_all_donors()
    patients    = get_all_patients()
    emergencies = get_active_emergencies_count()

    for col, (icon, val, label) in zip([k1, k2, k3, k4], [
        ("🩸", total_units,   "Total Blood Units"),
        ("👥", len(donors),   "Registered Donors"),
        ("🏥", len(patients), "Patients Registered"),
        ("🚨", emergencies,   "Active Emergencies"),
    ]):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:2rem;">{icon}</div>
                <div class="metric-value">{val}</div>
                <div class="metric-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Blood inventory — one st.markdown per row ─────────────────────────
    inv = get_inventory_summary()
    if inv:
        st.markdown("### 🩸 Blood Inventory by Group")
        max_units = max((r["available"] for r in inv), default=1) or 1

        st.markdown("""
        <div style="background:rgba(255,255,255,0.02); border:1px solid rgba(220,20,60,0.15);
                    border-radius:12px; padding:24px; margin:8px 0;">
        """, unsafe_allow_html=True)

        for item in inv:
            avail    = item["available"]
            reserved = item["reserved"]
            expired  = item["expired"]
            pct_avail = int((avail    / max_units) * 100)
            pct_res   = int((reserved / max_units) * 100)
            label_txt, emoji, level = get_stock_status(avail)
            level_color  = LEVEL_COLORS.get(level, "#aaaaaa")

            reserved_str = f" + {reserved} reserved" if reserved > 0 else ""
            expired_str  = f" ({expired} expired)"   if expired  > 0 else ""
            bar_text     = f"{avail} available{reserved_str}{expired_str}"

            # Each row rendered independently — no outer flex wrapper
            st.markdown(f"""
            <table style="width:100%; border-collapse:collapse; margin-bottom:14px;">
              <tr>
                <td style="width:50px; font-family:'Space Grotesk',sans-serif; font-weight:700;
                           font-size:0.95rem; color:#ff4d6d; text-align:right; padding-right:12px;
                           vertical-align:middle;">{item['blood_group']}</td>
                <td style="vertical-align:middle; padding-right:12px;">
                  <div style="height:32px; background:rgba(255,255,255,0.05);
                              border-radius:6px; position:relative; overflow:hidden;">
                    <div style="position:absolute; left:0; top:0; height:100%; width:{pct_avail}%;
                                background:linear-gradient(90deg,#8b0000,#dc143c,#ff4d6d);
                                border-radius:6px;"></div>
                    <div style="position:absolute; left:{pct_avail}%; top:0; height:100%; width:{pct_res}%;
                                background:rgba(255,165,0,0.6);"></div>
                    <div style="position:absolute; left:8px; top:7px; font-size:0.8rem;
                                color:rgba(255,255,255,0.9); font-weight:600; white-space:nowrap;">
                      {bar_text}
                    </div>
                  </div>
                </td>
                <td style="width:120px; font-size:0.8rem; color:{level_color};
                           font-weight:600; vertical-align:middle; white-space:nowrap;">
                  {emoji} {label_txt}
                </td>
              </tr>
            </table>
            """, unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

    # ── Donation stats — st.columns per blood group ───────────────────────
    st.markdown("### 💉 Donations by Blood Group")
    don_stats = get_donation_stats()
    if don_stats:
        max_don = max(d["total_units"] for d in don_stats) or 1
        chunk_size = 4
        for i in range(0, len(don_stats), chunk_size):
            chunk = don_stats[i:i + chunk_size]
            cols  = st.columns(len(chunk))
            for col, d in zip(cols, chunk):
                pct = int((d["total_units"] / max_don) * 100)
                with col:
                    st.markdown(f"""
                    <div style="background:rgba(255,255,255,0.03);
                                border:1px solid rgba(220,20,60,0.2);
                                border-radius:10px; padding:12px; text-align:center;">
                        <div style="font-family:'Space Grotesk',sans-serif; font-weight:700;
                                    color:#ff4d6d; font-size:1rem;">{d['blood_group']}</div>
                        <div style="height:60px; background:rgba(255,255,255,0.03); border-radius:4px;
                                    margin:8px 0; position:relative;">
                            <div style="position:absolute; bottom:0; width:100%; height:{pct}%;
                                        background:linear-gradient(180deg,#dc143c,#8b0000);
                                        border-radius:4px; min-height:4px;"></div>
                        </div>
                        <div style="font-size:1.2rem; font-weight:700; color:#f5e6ff;">{d['total_units']}</div>
                        <div style="font-size:0.7rem; color:rgba(232,213,245,0.5);">units</div>
                    </div>
                    """, unsafe_allow_html=True)

    # ── Request status breakdown — st.columns per status ─────────────────
    requests = get_all_requests()
    if requests:
        st.markdown("### 📋 Request Status Breakdown")
        status_counts: dict = {}
        for r in requests:
            s = r["status"]
            status_counts[s] = status_counts.get(s, 0) + 1

        total_req = len(requests)
        statuses  = list(status_counts.items())
        cols      = st.columns(len(statuses))
        for col, (status, count) in zip(cols, statuses):
            hex_color    = STATUS_COLORS.get(status, "#888888")
            border_color = hex_color + "55"
            pct          = int(count / total_req * 100)
            with col:
                st.markdown(f"""
                <div style="background:rgba(255,255,255,0.03);
                            border:1px solid {border_color};
                            border-radius:10px; padding:16px; text-align:center;">
                    <div style="font-size:1.8rem; font-weight:700; color:{hex_color};">{count}</div>
                    <div style="color:rgba(232,213,245,0.7); font-size:0.85rem;
                                text-transform:capitalize;">{status}</div>
                    <div style="font-size:0.75rem; color:{hex_color}; margin-top:4px;">{pct}%</div>
                </div>
                """, unsafe_allow_html=True)


# ─── Demand Prediction ───────────────────────────────────────────────────────

def _demand_prediction_section():
    st.markdown("### 🤖 AI Blood Demand Prediction")
    st.markdown("""
    <div style="background:rgba(33,150,243,0.08); border:1px solid rgba(33,150,243,0.25);
                border-radius:10px; padding:12px; margin-bottom:16px; font-size:0.9rem;
                color:rgba(232,213,245,0.8);">
        🧠 <strong>ML Algorithm:</strong> Weighted Moving Average + Trend Detection + Seasonal Adjustment.
        Predictions become more accurate with more historical data.
    </div>
    """, unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        selected_bg = st.selectbox("Select Blood Group to Predict", BLOOD_GROUPS)
    with c2:
        months_ahead = st.slider("Months to Predict Ahead", 1, 6, 3)

    history = get_demand_history()

    if st.button("🔮 Generate Prediction", use_container_width=True):
        predictions = predict_blood_demand(history, selected_bg, months_ahead)

        if predictions:
            st.markdown(f"#### Demand Forecast for **{selected_bg}** — Next {months_ahead} Months")

            # Prediction cards via st.columns
            pred_cols = st.columns(len(predictions))
            for col, pred in zip(pred_cols, predictions):
                trend_color = (
                    "#4caf50" if "Rising"    in pred["trend"] else
                    "#ff4d6d" if "Declining" in pred["trend"] else
                    "#ffa500"
                )
                with col:
                    st.markdown(f"""
                    <div style="background:rgba(255,255,255,0.03);
                                border:1px solid rgba(220,20,60,0.25);
                                border-radius:12px; padding:16px; text-align:center;">
                        <div style="font-size:0.85rem; color:rgba(232,213,245,0.6);">{pred['month']}</div>
                        <div style="font-size:2rem; font-weight:800; color:#ff4d6d;
                                    font-family:'Space Grotesk',sans-serif; margin:8px 0;">
                            {pred['predicted_units']}
                        </div>
                        <div style="font-size:0.75rem; color:rgba(232,213,245,0.5);">units predicted</div>
                        <div style="font-size:0.75rem; color:rgba(232,213,245,0.4); margin-top:4px;">
                            Range: {pred['lower_bound']} &ndash; {pred['upper_bound']}
                        </div>
                        <div style="font-size:0.75rem; color:{trend_color};
                                    margin-top:6px; font-weight:600;">{pred['trend']}</div>
                        <div style="margin-top:6px; font-size:0.7rem; color:rgba(232,213,245,0.4);">
                            Confidence: {pred['confidence']}%
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

            # Historical bar chart — table-based
            st.markdown("<br>", unsafe_allow_html=True)
            st.markdown("#### Historical Demand (Last 12 Months)")

            bg_hist = [d for d in history if d["blood_group"] == selected_bg]
            bg_hist.sort(key=lambda x: (x["year"], x["month"]))
            recent = bg_hist[-12:] if len(bg_hist) >= 12 else bg_hist

            if recent:
                max_h = max(r["units_requested"] for r in recent) or 1
                BAR_MAX_PX = 100

                td_cells = ""
                for r in recent:
                    h_req = max(int((r["units_requested"] / max_h) * BAR_MAX_PX), 4)
                    h_ful = max(int((r["units_fulfilled"]  / max_h) * BAR_MAX_PX), 2)
                    mo    = str(r["month"]).zfill(2)
                    yr    = str(r["year"])[-2:]
                    td_cells += f"""
                    <td style="vertical-align:bottom; text-align:center; padding:0 3px; width:7%;">
                      <div style="height:{BAR_MAX_PX}px; position:relative; background:rgba(220,20,60,0.2);
                                  border-radius:4px 4px 0 0;">
                        <div style="position:absolute; bottom:0; width:100%; height:{h_ful}px;
                                    background:linear-gradient(180deg,#dc143c,#8b0000);
                                    border-radius:4px 4px 0 0; min-height:2px;"></div>
                      </div>
                      <div style="font-size:0.55rem; color:rgba(232,213,245,0.4);
                                  margin-top:4px; white-space:nowrap;">{mo}/{yr}</div>
                    </td>"""

                st.markdown(f"""
                <div style="background:rgba(255,255,255,0.02); border:1px solid rgba(220,20,60,0.15);
                            border-radius:12px; padding:20px;">
                  <table style="width:100%; border-collapse:collapse;">
                    <tr>{td_cells}</tr>
                  </table>
                  <div style="margin-top:12px; font-size:0.75rem; color:rgba(232,213,245,0.6);">
                    <span style="color:rgba(220,20,60,0.5);">&#9608;</span> Requested &nbsp;
                    <span style="color:#dc143c;">&#9608;</span> Fulfilled
                  </div>
                </div>
                """, unsafe_allow_html=True)

        else:
            st.warning("Not enough historical data for reliable predictions. More data needed.")

    # Quick summary — all blood groups via st.columns
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("#### Quick Demand Summary — All Blood Groups (Next Month)")
    cols = st.columns(4)
    for i, bg in enumerate(BLOOD_GROUPS):
        preds = predict_blood_demand(history, bg, 1)
        with cols[i % 4]:
            if preds:
                p = preds[0]
                trend_icon  = "↑" if "Rising" in p["trend"] else "↓" if "Declining" in p["trend"] else "→"
                trend_color = (
                    "#ff4d6d" if "Rising"    in p["trend"] else
                    "#4caf50" if "Declining" in p["trend"] else
                    "#ffa500"
                )
                st.markdown(f"""
                <div style="background:rgba(255,255,255,0.03);
                            border:1px solid rgba(220,20,60,0.2);
                            border-radius:8px; padding:10px; text-align:center; margin-bottom:8px;">
                    <div style="font-weight:800; color:#ff4d6d;">{bg}</div>
                    <div style="font-size:1.4rem; font-weight:700; color:#f5e6ff;">{p['predicted_units']}</div>
                    <div style="font-size:0.75rem; color:rgba(232,213,245,0.5);">units/mo</div>
                    <div style="color:{trend_color}; font-size:0.8rem; font-weight:600;">
                        {trend_icon} {p['trend'].split()[-1]}
                    </div>
                </div>
                """, unsafe_allow_html=True)


# ─── Donor Map ───────────────────────────────────────────────────────────────

def _donor_map_section():
    st.markdown("### 🗺️ Donor Geographic Distribution")

    donors = get_all_donors()
    if not donors:
        st.info("No donors registered yet.")
        return

    city_counts: dict = {}
    for d in donors:
        city = d.get("city", "Unknown")
        city_counts[city] = city_counts.get(city, 0) + 1

    map_data = [
        {"lat": d["latitude"], "lon": d["longitude"]}
        for d in donors if d.get("latitude") and d.get("longitude")
    ]
    if map_data:
        st.markdown("#### Donor Locations")
        st.map(pd.DataFrame(map_data), zoom=5)
    else:
        st.info("No location data available for map view.")

    # City bar chart — table rows
    st.markdown("#### Donors by City")
    city_sorted = sorted(city_counts.items(), key=lambda x: -x[1])
    max_d = city_sorted[0][1] if city_sorted else 1

    for city, count in city_sorted:
        pct = int(count / max_d * 100)
        st.markdown(f"""
        <table style="width:100%; border-collapse:collapse; margin-bottom:8px;">
          <tr>
            <td style="width:130px; color:rgba(232,213,245,0.8); font-size:0.9rem;
                       vertical-align:middle; padding-right:10px;
                       white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{city}</td>
            <td style="vertical-align:middle;">
              <div style="height:24px; background:rgba(255,255,255,0.05);
                          border-radius:4px; overflow:hidden; position:relative;">
                <div style="height:100%; width:{pct}%;
                            background:linear-gradient(90deg,#8b0000,#dc143c);
                            border-radius:4px; position:absolute; top:0; left:0;"></div>
                <span style="position:absolute; left:10px; top:4px; color:white;
                             font-size:0.75rem; font-weight:600;">{count}</span>
              </div>
            </td>
          </tr>
        </table>
        """, unsafe_allow_html=True)

    # Blood group distribution — st.columns
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("#### Donor Blood Group Distribution")
    bg_counts: dict = {}
    for d in donors:
        bg_counts[d["blood_group"]] = bg_counts.get(d["blood_group"], 0) + 1
    total = sum(bg_counts.values()) or 1

    cols = st.columns(len(BLOOD_GROUPS))
    for col, bg in zip(cols, BLOOD_GROUPS):
        count = bg_counts.get(bg, 0)
        pct   = round(count / total * 100, 1)
        with col:
            st.markdown(f"""
            <div style="background:rgba(220,20,60,0.08);
                        border:1px solid rgba(220,20,60,0.25);
                        border-radius:10px; padding:14px 8px; text-align:center;">
                <div style="font-family:'Space Grotesk',sans-serif; font-weight:700;
                            color:#ff4d6d;">{bg}</div>
                <div style="font-size:1.6rem; font-weight:800; color:#f5e6ff;">{count}</div>
                <div style="font-size:0.75rem; color:rgba(232,213,245,0.5);">{pct}%</div>
            </div>
            """, unsafe_allow_html=True)


# ─── Reports ─────────────────────────────────────────────────────────────────

def _reports_section():
    st.markdown("### 📋 System Reports")

    report_type = st.selectbox("Select Report", [
        "Inventory Status Report",
        "Donor Activity Report",
        "Blood Request Summary",
        "Emergency Request Log",
        "Expiry Alert Report",
    ])

    if st.button("📄 Generate Report", use_container_width=True):
        st.markdown(f"#### {report_type}")
        st.markdown(f"*Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}*")
        st.markdown("---")

        if report_type == "Inventory Status Report":
            inv = get_inventory_summary()
            if inv:
                df = pd.DataFrame(inv)
                df.columns = ["Blood Group", "Available", "Reserved", "Expired", "Total Entries"]
                df["Status"]      = df["Available"].apply(lambda u: get_stock_status(u)[0])
                df["Alert Level"] = df["Available"].apply(lambda u: get_stock_status(u)[1])
                st.dataframe(df, use_container_width=True, hide_index=True)
                critical = [r for r in inv if r["available"] <= 5]
                if critical:
                    st.error(
                        f"⚠️ CRITICAL: {len(critical)} blood group(s) at critically low levels: "
                        + ", ".join(r["blood_group"] for r in critical)
                    )

        elif report_type == "Donor Activity Report":
            donors = get_all_donors()
            df = pd.DataFrame([{
                "Name":            d["name"],
                "Blood Group":     d["blood_group"],
                "City":            d.get("city", ""),
                "Total Donations": d.get("total_donations", 0),
                "Last Donation":   d.get("last_donation_date", "Never"),
                "Available":       "Yes" if d.get("is_available") else "No",
            } for d in donors])
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.info(
                f"📊 **Summary:** {len(donors)} total donors | "
                f"{sum(1 for d in donors if d.get('is_available'))} available | "
                f"Total donations: {sum(d.get('total_donations', 0) for d in donors)}"
            )

        elif report_type == "Blood Request Summary":
            requests = get_all_requests()
            df = pd.DataFrame([{
                "ID":          r["id"],
                "Patient":     r.get("patient_name", ""),
                "Blood Group": r["blood_group"],
                "Units":       r["units_required"],
                "Priority":    r["priority"].upper(),
                "Status":      r["status"].upper(),
                "Hospital":    r.get("hospital", ""),
                "Date":        r["created_at"][:10],
            } for r in requests])
            st.dataframe(df, use_container_width=True, hide_index=True)

        elif report_type == "Emergency Request Log":
            emergencies = get_emergency_requests()
            df = pd.DataFrame([{
                "ID":          e["id"],
                "Patient":     e["requester_name"],
                "Phone":       e["requester_phone"],
                "Blood Group": e["blood_group"],
                "Units":       e["units_needed"],
                "Hospital":    e["hospital"],
                "City":        e.get("city", ""),
                "Status":      e["status"].upper(),
                "Date":        e["created_at"][:16],
            } for e in emergencies])
            st.dataframe(df, use_container_width=True, hide_index=True)

        elif report_type == "Expiry Alert Report":
            exp7  = get_expiring_stock(7)
            exp14 = get_expiring_stock(14)
            if exp7:
                st.error(f"🔴 {len(exp7)} batch(es) expiring within 7 days")
                df = pd.DataFrame(exp7)[["id", "blood_group", "quantity_units", "expiry_date", "storage_location"]]
                st.dataframe(df, use_container_width=True, hide_index=True)
            if not exp7 and not exp14:
                st.success("✅ No expiry alerts. All stock is well within date.")

        st.markdown("---")
        st.caption("⚠️ This report is for internal use only. BloodLink Cloud Blood Bank System.")
