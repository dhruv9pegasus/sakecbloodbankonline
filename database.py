"""
Database Utilities - SQLite (simulates cloud DB)
Handles all database operations for the Blood Bank system.
"""

import sqlite3
import os
import hashlib
import uuid
from datetime import datetime, date, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "bloodbank.db")


def get_conn():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def generate_id() -> str:
    return str(uuid.uuid4())[:8].upper()


# ─── Schema ─────────────────────────────────────────────────────────────────────
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'donor', 'patient')),
    email TEXT,
    phone TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS donors (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id),
    name TEXT NOT NULL,
    blood_group TEXT NOT NULL,
    age INTEGER,
    gender TEXT,
    phone TEXT,
    email TEXT,
    address TEXT,
    city TEXT,
    state TEXT,
    pincode TEXT,
    latitude REAL,
    longitude REAL,
    last_donation_date TEXT,
    total_donations INTEGER DEFAULT 0,
    is_available INTEGER DEFAULT 1,
    medical_conditions TEXT,
    registered_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS patients (
    id TEXT PRIMARY KEY,
    user_id TEXT REFERENCES users(id),
    name TEXT NOT NULL,
    blood_group TEXT NOT NULL,
    age INTEGER,
    gender TEXT,
    phone TEXT,
    email TEXT,
    address TEXT,
    city TEXT,
    hospital TEXT,
    doctor_name TEXT,
    medical_condition TEXT,
    registered_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS blood_inventory (
    id TEXT PRIMARY KEY,
    blood_group TEXT NOT NULL,
    quantity_units INTEGER NOT NULL DEFAULT 0,
    storage_location TEXT,
    collection_date TEXT,
    expiry_date TEXT,
    donor_id TEXT REFERENCES donors(id),
    status TEXT DEFAULT 'available' CHECK(status IN ('available', 'reserved', 'expired', 'used')),
    added_by TEXT,
    notes TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS blood_requests (
    id TEXT PRIMARY KEY,
    patient_id TEXT REFERENCES patients(id),
    patient_name TEXT,
    blood_group TEXT NOT NULL,
    units_required INTEGER NOT NULL,
    units_fulfilled INTEGER DEFAULT 0,
    priority TEXT DEFAULT 'normal' CHECK(priority IN ('normal', 'urgent', 'critical')),
    status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'fulfilled', 'cancelled')),
    hospital TEXT,
    required_by_date TEXT,
    reason TEXT,
    notes TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS emergency_requests (
    id TEXT PRIMARY KEY,
    requester_name TEXT NOT NULL,
    requester_phone TEXT NOT NULL,
    blood_group TEXT NOT NULL,
    units_needed INTEGER DEFAULT 1,
    hospital TEXT NOT NULL,
    city TEXT,
    description TEXT,
    status TEXT DEFAULT 'active' CHECK(status IN ('active', 'resolved', 'cancelled')),
    notified_donors INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now')),
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS donations (
    id TEXT PRIMARY KEY,
    donor_id TEXT REFERENCES donors(id),
    blood_group TEXT NOT NULL,
    units_donated INTEGER DEFAULT 1,
    donation_date TEXT DEFAULT (date('now')),
    hospital TEXT,
    inventory_id TEXT REFERENCES blood_inventory(id),
    notes TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,
    recipient_id TEXT,
    recipient_role TEXT,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    type TEXT DEFAULT 'info' CHECK(type IN ('info', 'warning', 'emergency', 'expiry')),
    is_read INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS demand_history (
    id TEXT PRIMARY KEY,
    blood_group TEXT NOT NULL,
    month TEXT NOT NULL,
    year INTEGER NOT NULL,
    units_requested INTEGER DEFAULT 0,
    units_fulfilled INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);
"""


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    _seed_demo_data(conn)
    conn.close()


def _seed_demo_data(conn):
    """Seed initial demo data if DB is empty."""
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] > 0:
        return  # Already seeded

    blood_groups = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]
    cities = ["Mumbai", "Delhi", "Bangalore", "Chennai", "Kolkata", "Hyderabad", "Pune", "Ahmedabad"]
    hospitals = ["AIIMS", "Apollo Hospital", "Fortis Healthcare", "Max Hospital", "Manipal Hospital", "Lilavati Hospital"]

    # Admin user
    admin_id = generate_id()
    cur.execute("INSERT INTO users (id, username, password_hash, role, email, phone) VALUES (?,?,?,?,?,?)",
                (admin_id, "admin", hash_password("admin123"), "admin", "admin@bloodlink.com", "9999999999"))

    # Donors
    donor_users = []
    for i in range(1, 16):
        uid = generate_id()
        uname = f"donor{i}"
        cur.execute("INSERT INTO users (id, username, password_hash, role, email, phone) VALUES (?,?,?,?,?,?)",
                    (uid, uname, hash_password("donor123"), "donor", f"donor{i}@example.com", f"98{i:08d}"))
        donor_users.append(uid)

    donor_ids = []
    names_m = ["Ravi Kumar", "Arjun Singh", "Vikram Sharma", "Suresh Patel", "Rohit Gupta",
               "Amit Joshi", "Rahul Verma", "Deepak Nair", "Arun Reddy", "Sanjay Mehta"]
    names_f = ["Priya Sharma", "Anjali Gupta", "Sneha Patel", "Divya Reddy", "Kavita Singh"]
    all_names = names_m + names_f

    for i, uid in enumerate(donor_users):
        did = generate_id()
        bg = blood_groups[i % len(blood_groups)]
        city = cities[i % len(cities)]
        gender = "Male" if i < 10 else "Female"
        lat = 18.9 + random.uniform(-2, 2)
        lon = 72.8 + random.uniform(-2, 2)
        last_don = (date.today() - timedelta(days=random.randint(60, 365))).isoformat()
        cur.execute("""INSERT INTO donors (id, user_id, name, blood_group, age, gender, phone, email,
                       address, city, state, pincode, latitude, longitude, last_donation_date,
                       total_donations, is_available) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (did, uid, all_names[i], bg, random.randint(20, 55), gender,
                     f"98{i:08d}", f"donor{i+1}@example.com",
                     f"{i+1} Main Street", city, "Maharashtra", f"4{i:05d}",
                     lat, lon, last_don, random.randint(1, 20), 1))
        donor_ids.append(did)

    # Patients
    for i in range(1, 9):
        uid = generate_id()
        cur.execute("INSERT INTO users (id, username, password_hash, role, email, phone) VALUES (?,?,?,?,?,?)",
                    (uid, f"patient{i}", hash_password("patient123"), "patient",
                     f"patient{i}@example.com", f"87{i:08d}"))
        pid = generate_id()
        bg = blood_groups[i % len(blood_groups)]
        cur.execute("""INSERT INTO patients (id, user_id, name, blood_group, age, gender, phone, email,
                       address, city, hospital, doctor_name, medical_condition) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (pid, uid, f"Patient {i}", bg, random.randint(20, 70), "Male" if i % 2 else "Female",
                     f"87{i:08d}", f"patient{i}@example.com", f"{i} Hospital Road",
                     cities[i % len(cities)], hospitals[i % len(hospitals)],
                     f"Dr. Smith {i}", "Thalassemia" if i % 3 == 0 else "Surgery" if i % 3 == 1 else "Anemia"))

    # Blood Inventory
    inv_ids = []
    for _ in range(40):
        iid = generate_id()
        bg = random.choice(blood_groups)
        col_date = (date.today() - timedelta(days=random.randint(1, 30))).isoformat()
        exp_date = (date.today() + timedelta(days=random.randint(-5, 40))).isoformat()
        qty = random.randint(1, 10)
        status = "expired" if exp_date < date.today().isoformat() else "available"
        cur.execute("""INSERT INTO blood_inventory (id, blood_group, quantity_units, storage_location,
                       collection_date, expiry_date, donor_id, status, added_by)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (iid, bg, qty, random.choice(["Refrigerator A", "Refrigerator B", "Cold Storage 1"]),
                     col_date, exp_date, random.choice(donor_ids), status, admin_id))
        inv_ids.append(iid)

    # Blood Requests
    for i in range(1, 10):
        rid = generate_id()
        bg = random.choice(blood_groups)
        priority = random.choice(["normal", "urgent", "critical"])
        status = random.choice(["pending", "approved", "fulfilled"])
        cur.execute("""INSERT INTO blood_requests (id, patient_name, blood_group, units_required,
                       priority, status, hospital, reason, required_by_date) VALUES (?,?,?,?,?,?,?,?,?)""",
                    (rid, f"Patient {i}", bg, random.randint(1, 4),
                     priority, status, random.choice(hospitals),
                     "Scheduled surgery" if i % 2 else "Emergency treatment",
                     (date.today() + timedelta(days=random.randint(1, 14))).isoformat()))

    # Emergency Requests
    for i in range(1, 5):
        eid = generate_id()
        bg = random.choice(blood_groups)
        cur.execute("""INSERT INTO emergency_requests (id, requester_name, requester_phone, blood_group,
                       units_needed, hospital, city, description, status)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (eid, f"Emergency Patient {i}", f"91{i:09d}", bg, random.randint(1, 3),
                     random.choice(hospitals), random.choice(cities),
                     f"Urgent requirement for {bg} blood - Emergency case {i}",
                     "active" if i <= 3 else "resolved"))

    # Donations
    for i, did in enumerate(donor_ids[:10]):
        don_id = generate_id()
        bg = blood_groups[i % len(blood_groups)]
        cur.execute("""INSERT INTO donations (id, donor_id, blood_group, units_donated, donation_date, hospital)
                       VALUES (?,?,?,?,?,?)""",
                    (don_id, did, bg, 1,
                     (date.today() - timedelta(days=random.randint(1, 200))).isoformat(),
                     random.choice(hospitals)))

    # Demand History (last 12 months)
    for bg in blood_groups:
        for m in range(1, 13):
            month_date = date.today().replace(day=1) - timedelta(days=30 * (12 - m))
            dhid = generate_id()
            req = random.randint(5, 50)
            ful = random.randint(3, req)
            cur.execute("""INSERT INTO demand_history (id, blood_group, month, year, units_requested, units_fulfilled)
                           VALUES (?,?,?,?,?,?)""",
                        (dhid, bg, f"{month_date.month:02d}", month_date.year, req, ful))

    conn.commit()


# ─── User Queries ────────────────────────────────────────────────────────────────
def get_user_by_credentials(username, password):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM users WHERE username=? AND password_hash=? AND is_active=1",
        (username, hash_password(password))
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_users():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_user(username, password, role, email="", phone=""):
    conn = get_conn()
    uid = generate_id()
    try:
        conn.execute("INSERT INTO users (id, username, password_hash, role, email, phone) VALUES (?,?,?,?,?,?)",
                     (uid, username, hash_password(password), role, email, phone))
        conn.commit()
        return uid
    except Exception as e:
        return None
    finally:
        conn.close()


def toggle_user_status(user_id):
    conn = get_conn()
    conn.execute("UPDATE users SET is_active = 1 - is_active WHERE id=?", (user_id,))
    conn.commit()
    conn.close()


# ─── Donor Queries ───────────────────────────────────────────────────────────────
def get_all_donors():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM donors ORDER BY registered_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_donor_by_user_id(user_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM donors WHERE user_id=?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_donors_by_blood_group(blood_group):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM donors WHERE blood_group=? AND is_available=1 ORDER BY last_donation_date ASC",
        (blood_group,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def register_donor(data: dict, user_id=None):
    conn = get_conn()
    did = generate_id()
    try:
        conn.execute("""INSERT INTO donors (id, user_id, name, blood_group, age, gender, phone, email,
                        address, city, state, pincode, latitude, longitude, medical_conditions)
                        VALUES (:id,:user_id,:name,:blood_group,:age,:gender,:phone,:email,
                        :address,:city,:state,:pincode,:latitude,:longitude,:medical_conditions)""",
                     {**data, "id": did, "user_id": user_id,
                      "latitude": data.get("latitude", 0),
                      "longitude": data.get("longitude", 0),
                      "medical_conditions": data.get("medical_conditions", "")})
        conn.commit()
        return did
    except Exception as e:
        return None
    finally:
        conn.close()


def update_donor(donor_id, data: dict):
    conn = get_conn()
    fields = ", ".join(f"{k}=?" for k in data)
    vals = list(data.values()) + [donor_id]
    conn.execute(f"UPDATE donors SET {fields} WHERE id=?", vals)
    conn.commit()
    conn.close()


def get_available_donors_count():
    conn = get_conn()
    row = conn.execute("SELECT COUNT(*) as cnt FROM donors WHERE is_available=1").fetchone()
    conn.close()
    return row["cnt"]


# ─── Patient Queries ─────────────────────────────────────────────────────────────
def get_all_patients():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM patients ORDER BY registered_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_patient_by_user_id(user_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM patients WHERE user_id=?", (user_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def register_patient(data: dict, user_id=None):
    conn = get_conn()
    pid = generate_id()
    try:
        conn.execute("""INSERT INTO patients (id, user_id, name, blood_group, age, gender, phone, email,
                        address, city, hospital, doctor_name, medical_condition)
                        VALUES (:id,:user_id,:name,:blood_group,:age,:gender,:phone,:email,
                        :address,:city,:hospital,:doctor_name,:medical_condition)""",
                     {**data, "id": pid, "user_id": user_id,
                      "doctor_name": data.get("doctor_name", ""),
                      "medical_condition": data.get("medical_condition", "")})
        conn.commit()
        return pid
    except Exception as e:
        return None
    finally:
        conn.close()


def update_patient(patient_id, data: dict):
    conn = get_conn()
    fields = ", ".join(f"{k}=?" for k in data)
    vals = list(data.values()) + [patient_id]
    conn.execute(f"UPDATE patients SET {fields} WHERE id=?", vals)
    conn.commit()
    conn.close()


# ─── Inventory Queries ───────────────────────────────────────────────────────────
def get_inventory():
    conn = get_conn()
    rows = conn.execute("""
        SELECT bi.*, d.name as donor_name
        FROM blood_inventory bi
        LEFT JOIN donors d ON bi.donor_id = d.id
        ORDER BY bi.created_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_inventory_summary():
    conn = get_conn()
    rows = conn.execute("""
        SELECT blood_group,
               SUM(CASE WHEN status='available' THEN quantity_units ELSE 0 END) as available,
               SUM(CASE WHEN status='reserved' THEN quantity_units ELSE 0 END) as reserved,
               SUM(CASE WHEN status='expired' THEN quantity_units ELSE 0 END) as expired,
               COUNT(*) as total_entries
        FROM blood_inventory
        GROUP BY blood_group
        ORDER BY blood_group
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_blood_stock(data: dict):
    conn = get_conn()
    iid = generate_id()
    try:
        conn.execute("""INSERT INTO blood_inventory (id, blood_group, quantity_units, storage_location,
                        collection_date, expiry_date, donor_id, added_by, notes)
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                     (iid, data["blood_group"], data["quantity_units"],
                      data.get("storage_location", ""), data.get("collection_date", date.today().isoformat()),
                      data["expiry_date"], data.get("donor_id"), data.get("added_by"), data.get("notes", "")))
        conn.commit()
        return iid
    except Exception as e:
        return None
    finally:
        conn.close()


def update_inventory_item(inv_id, data: dict):
    conn = get_conn()
    data["updated_at"] = datetime.now().isoformat()
    fields = ", ".join(f"{k}=?" for k in data)
    vals = list(data.values()) + [inv_id]
    conn.execute(f"UPDATE blood_inventory SET {fields} WHERE id=?", vals)
    conn.commit()
    conn.close()


def delete_inventory_item(inv_id):
    conn = get_conn()
    conn.execute("DELETE FROM blood_inventory WHERE id=?", (inv_id,))
    conn.commit()
    conn.close()


def get_expiring_stock(days=7):
    conn = get_conn()
    threshold = (date.today() + timedelta(days=days)).isoformat()
    rows = conn.execute("""
        SELECT * FROM blood_inventory
        WHERE expiry_date <= ? AND expiry_date >= ? AND status='available'
        ORDER BY expiry_date ASC
    """, (threshold, date.today().isoformat())).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_total_available_units():
    conn = get_conn()
    row = conn.execute(
        "SELECT COALESCE(SUM(quantity_units),0) as total FROM blood_inventory WHERE status='available'"
    ).fetchone()
    conn.close()
    return row["total"]


# ─── Request Queries ─────────────────────────────────────────────────────────────
def get_all_requests():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM blood_requests ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_requests_by_patient(patient_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM blood_requests WHERE patient_id=? ORDER BY created_at DESC", (patient_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_blood_request(data: dict):
    conn = get_conn()
    rid = generate_id()
    try:
        conn.execute("""INSERT INTO blood_requests (id, patient_id, patient_name, blood_group,
                        units_required, priority, hospital, reason, notes, required_by_date)
                        VALUES (?,?,?,?,?,?,?,?,?,?)""",
                     (rid, data.get("patient_id"), data.get("patient_name"),
                      data["blood_group"], data["units_required"],
                      data.get("priority", "normal"), data.get("hospital"),
                      data.get("reason"), data.get("notes"), data.get("required_by_date")))
        conn.commit()
        return rid
    except Exception as e:
        return None
    finally:
        conn.close()


def update_request_status(req_id, status):
    conn = get_conn()
    conn.execute("UPDATE blood_requests SET status=?, updated_at=? WHERE id=?",
                 (status, datetime.now().isoformat(), req_id))
    conn.commit()
    conn.close()


def get_pending_requests_count():
    conn = get_conn()
    row = conn.execute("SELECT COUNT(*) as cnt FROM blood_requests WHERE status='pending'").fetchone()
    conn.close()
    return row["cnt"]


# ─── Emergency Queries ───────────────────────────────────────────────────────────
def get_emergency_requests(status=None):
    conn = get_conn()
    if status:
        rows = conn.execute(
            "SELECT * FROM emergency_requests WHERE status=? ORDER BY created_at DESC", (status,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM emergency_requests ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_emergency_request(data: dict):
    conn = get_conn()
    eid = generate_id()
    try:
        conn.execute("""INSERT INTO emergency_requests (id, requester_name, requester_phone,
                        blood_group, units_needed, hospital, city, description)
                        VALUES (?,?,?,?,?,?,?,?)""",
                     (eid, data["requester_name"], data["requester_phone"],
                      data["blood_group"], data.get("units_needed", 1),
                      data["hospital"], data.get("city"), data.get("description")))
        conn.commit()
        return eid
    except Exception as e:
        return None
    finally:
        conn.close()


def resolve_emergency(eid):
    conn = get_conn()
    conn.execute("UPDATE emergency_requests SET status='resolved', resolved_at=? WHERE id=?",
                 (datetime.now().isoformat(), eid))
    conn.commit()
    conn.close()


def get_active_emergencies_count():
    conn = get_conn()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM emergency_requests WHERE status='active'"
    ).fetchone()
    conn.close()
    return row["cnt"]


# ─── Donation Queries ────────────────────────────────────────────────────────────
def add_donation(data: dict):
    conn = get_conn()
    did = generate_id()
    try:
        conn.execute("""INSERT INTO donations (id, donor_id, blood_group, units_donated, donation_date, hospital)
                        VALUES (?,?,?,?,?,?)""",
                     (did, data["donor_id"], data["blood_group"],
                      data.get("units_donated", 1), data.get("donation_date", date.today().isoformat()),
                      data.get("hospital")))
        conn.execute("""UPDATE donors SET last_donation_date=?, total_donations=total_donations+1 WHERE id=?""",
                     (data.get("donation_date", date.today().isoformat()), data["donor_id"]))
        conn.commit()
        return did
    except Exception as e:
        return None
    finally:
        conn.close()


def get_donations_by_donor(donor_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM donations WHERE donor_id=? ORDER BY donation_date DESC", (donor_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_donation_stats():
    conn = get_conn()
    rows = conn.execute("""
        SELECT blood_group, COUNT(*) as count, SUM(units_donated) as total_units
        FROM donations
        GROUP BY blood_group
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Demand History ──────────────────────────────────────────────────────────────
def get_demand_history():
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM demand_history ORDER BY year ASC, month ASC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Notifications ───────────────────────────────────────────────────────────────
def add_notification(recipient_id, recipient_role, title, message, ntype="info"):
    conn = get_conn()
    nid = generate_id()
    conn.execute("""INSERT INTO notifications (id, recipient_id, recipient_role, title, message, type)
                    VALUES (?,?,?,?,?,?)""",
                 (nid, recipient_id, recipient_role, title, message, ntype))
    conn.commit()
    conn.close()


def get_notifications(recipient_id=None, recipient_role=None):
    conn = get_conn()
    if recipient_id:
        rows = conn.execute("""
            SELECT * FROM notifications
            WHERE (recipient_id=? OR recipient_id IS NULL)
            ORDER BY created_at DESC LIMIT 20
        """, (recipient_id,)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM notifications ORDER BY created_at DESC LIMIT 20"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_notifications_read(recipient_id):
    conn = get_conn()
    conn.execute("UPDATE notifications SET is_read=1 WHERE recipient_id=?", (recipient_id,))
    conn.commit()
    conn.close()
