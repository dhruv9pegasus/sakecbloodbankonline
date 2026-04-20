"""
AI/ML Utilities for BloodLink Blood Bank System
- AI-based donor matching
- Blood demand prediction using ML
- Nearest donor search
"""

import math
import random
from datetime import date, timedelta
from typing import List, Dict, Optional


# ─── Blood Compatibility Matrix ───────────────────────────────────────────────────
COMPATIBLE_DONORS = {
    "A+":  ["A+", "A-", "O+", "O-"],
    "A-":  ["A-", "O-"],
    "B+":  ["B+", "B-", "O+", "O-"],
    "B-":  ["B-", "O-"],
    "AB+": ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"],
    "AB-": ["A-", "B-", "O-", "AB-"],
    "O+":  ["O+", "O-"],
    "O-":  ["O-"],
}

COMPATIBLE_RECIPIENTS = {
    "O-":  ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"],
    "O+":  ["A+", "B+", "O+", "AB+"],
    "A-":  ["A+", "A-", "AB+", "AB-"],
    "A+":  ["A+", "AB+"],
    "B-":  ["B+", "B-", "AB+", "AB-"],
    "B+":  ["B+", "AB+"],
    "AB-": ["AB+", "AB-"],
    "AB+": ["AB+"],
}


def haversine_distance(lat1, lon1, lat2, lon2) -> float:
    """Calculate distance between two coordinates in km."""
    R = 6371
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def score_donor(donor: Dict, blood_group: str, patient_lat=None, patient_lon=None) -> float:
    """
    AI-based donor scoring algorithm.
    Factors: compatibility, availability, recency, distance, donation history
    """
    score = 0.0

    # 1. Blood compatibility (0-40 pts)
    compatible_groups = COMPATIBLE_DONORS.get(blood_group, [])
    if donor["blood_group"] == blood_group:
        score += 40  # Exact match
    elif donor["blood_group"] in compatible_groups:
        score += 25  # Compatible

    # 2. Availability (0-20 pts)
    if donor.get("is_available"):
        score += 20

    # 3. Last donation recency (0-20 pts) - further back = better
    if donor.get("last_donation_date"):
        try:
            last_don = date.fromisoformat(donor["last_donation_date"])
            days_since = (date.today() - last_don).days
            # Minimum 90 days between donations
            if days_since >= 90:
                recency_score = min(20, (days_since - 90) / 10)
                score += recency_score
        except:
            pass

    # 4. Distance (0-15 pts) - closer is better
    if patient_lat and patient_lon and donor.get("latitude") and donor.get("longitude"):
        dist = haversine_distance(patient_lat, patient_lon, donor["latitude"], donor["longitude"])
        dist_score = max(0, 15 - (dist / 10))
        score += dist_score
    else:
        score += 7  # Neutral if no location

    # 5. Donation experience (0-5 pts)
    total = donor.get("total_donations", 0)
    score += min(5, total * 0.5)

    return round(score, 2)


def match_donors(
    donors: List[Dict],
    blood_group: str,
    patient_lat: Optional[float] = None,
    patient_lon: Optional[float] = None,
    top_n: int = 10
) -> List[Dict]:
    """
    AI-based donor matching: rank all donors for a given blood group request.
    Returns top_n scored donors.
    """
    scored = []
    for donor in donors:
        s = score_donor(donor, blood_group, patient_lat, patient_lon)
        if s > 0:
            scored.append({**donor, "ai_score": s, "is_compatible": True})

    scored.sort(key=lambda x: x["ai_score"], reverse=True)
    return scored[:top_n]


def find_nearest_donors(donors: List[Dict], lat: float, lon: float, blood_group: str = None, radius_km: float = 50) -> List[Dict]:
    """Find donors within radius, optionally filtered by blood group."""
    result = []
    for donor in donors:
        if not donor.get("latitude") or not donor.get("longitude"):
            continue
        if blood_group and donor["blood_group"] not in COMPATIBLE_DONORS.get(blood_group, [donor["blood_group"]]):
            continue
        dist = haversine_distance(lat, lon, donor["latitude"], donor["longitude"])
        if dist <= radius_km:
            result.append({**donor, "distance_km": round(dist, 1)})
    result.sort(key=lambda x: x["distance_km"])
    return result


# ─── Blood Demand Prediction (ML-lite) ──────────────────────────────────────────
def predict_blood_demand(demand_history: List[Dict], blood_group: str, months_ahead: int = 3) -> List[Dict]:
    """
    Simple demand prediction using weighted moving average + trend detection.
    In production, you'd use ARIMA, Prophet, or LSTM — this is an interpretable ML-lite approach.
    """
    # Filter for blood group
    bg_data = [d for d in demand_history if d["blood_group"] == blood_group]
    bg_data.sort(key=lambda x: (x["year"], x["month"]))

    if len(bg_data) < 3:
        return []

    # Extract request values
    values = [d["units_requested"] for d in bg_data]

    # Calculate weighted moving average (recent months weighted more)
    def wma(data, window=6):
        if len(data) < window:
            window = len(data)
        weights = list(range(1, window + 1))
        recent = data[-window:]
        return sum(w * v for w, v in zip(weights, recent)) / sum(weights)

    # Trend (linear regression slope on last 6 months)
    def trend_slope(data, window=6):
        recent = data[-window:] if len(data) >= window else data
        n = len(recent)
        if n < 2:
            return 0
        x_mean = (n - 1) / 2
        y_mean = sum(recent) / n
        num = sum((i - x_mean) * (v - y_mean) for i, v in enumerate(recent))
        den = sum((i - x_mean) ** 2 for i in range(n))
        return num / den if den != 0 else 0

    base = wma(values)
    slope = trend_slope(values)

    # Seasonal factor (simple: same month last year vs average)
    last_month_num = int(bg_data[-1]["month"])
    seasonal_factors = {}
    for d in bg_data:
        m = int(d["month"])
        seasonal_factors.setdefault(m, []).append(d["units_requested"])

    predictions = []
    for i in range(1, months_ahead + 1):
        pred_month = (last_month_num + i - 1) % 12 + 1
        trend_component = slope * i
        seasonal = 1.0
        if pred_month in seasonal_factors and len(seasonal_factors[pred_month]) > 0:
            month_avg = sum(seasonal_factors[pred_month]) / len(seasonal_factors[pred_month])
            overall_avg = sum(values) / len(values) if values else 1
            seasonal = month_avg / overall_avg if overall_avg > 0 else 1.0

        predicted = max(0, (base + trend_component) * seasonal)
        confidence = min(95, 60 + len(bg_data) * 2)  # More data = higher confidence

        # Compute the actual month name
        from datetime import date
        last_year = bg_data[-1]["year"]
        pred_year = last_year if pred_month > last_month_num else last_year + 1
        pred_date = date(pred_year, pred_month, 1)

        predictions.append({
            "month": pred_date.strftime("%b %Y"),
            "predicted_units": round(predicted),
            "lower_bound": round(predicted * 0.8),
            "upper_bound": round(predicted * 1.2),
            "confidence": confidence,
            "trend": "↑ Rising" if slope > 0.5 else "↓ Declining" if slope < -0.5 else "→ Stable",
        })

    return predictions


def get_stock_status(available_units: int) -> tuple:
    """Return status label and color for inventory level."""
    if available_units <= 0:
        return "Out of Stock", "🔴", "critical"
    elif available_units <= 5:
        return "Critical Low", "🔴", "critical"
    elif available_units <= 15:
        return "Low Stock", "🟠", "low"
    elif available_units <= 30:
        return "Moderate", "🟡", "moderate"
    else:
        return "Adequate", "🟢", "ok"


def get_donor_eligibility_days(last_donation_date_str: str) -> int:
    """Returns days until donor is eligible again (90-day rule)."""
    if not last_donation_date_str:
        return 0
    try:
        last = date.fromisoformat(last_donation_date_str)
        eligible_date = last + timedelta(days=90)
        days_left = (eligible_date - date.today()).days
        return max(0, days_left)
    except:
        return 0
