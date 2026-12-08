import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta

import bcrypt

from config import DB_PATH, BASE_DIR


@contextmanager
def connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def initialize_database():
    schema = (BASE_DIR / "database" / "schema.sql").read_text(encoding="utf-8")
    with connection() as conn:
        conn.executescript(schema)
        agreement_columns = {row["name"] for row in conn.execute("PRAGMA table_info(rental_agreements)")}
        if "chain_rent_wei" not in agreement_columns:
            conn.execute("ALTER TABLE rental_agreements ADD COLUMN chain_rent_wei TEXT DEFAULT ''")
        if "chain_deposit_wei" not in agreement_columns:
            conn.execute("ALTER TABLE rental_agreements ADD COLUMN chain_deposit_wei TEXT DEFAULT ''")
        transaction_columns = {row["name"] for row in conn.execute("PRAGMA table_info(blockchain_transactions)")}
        if "currency" not in transaction_columns:
            conn.execute("ALTER TABLE blockchain_transactions ADD COLUMN currency TEXT NOT NULL DEFAULT 'USD'")
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            _seed(conn)


def _seed(conn):
    accounts = [
        ("Avery Morgan", "admin@smartrent.demo", "Admin123!", "admin", ""),
        ("Jordan Lee", "landlord@smartrent.demo", "Landlord123!", "landlord", "0x71C7656EC7ab88b098defB751B7401B5f6d8976F"),
        ("Taylor Reed", "tenant@smartrent.demo", "Tenant123!", "tenant", "0x8ba1f109551bD432803012645Ac136ddd64DBA72"),
        ("Morgan Chen", "tenant2@smartrent.demo", "Tenant123!", "tenant", "0xAb8483F64d9C6d1EcF9b849Ae677dD3315835cb2"),
    ]
    user_ids = {}
    for name, email, password, role, wallet in accounts:
        password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        cursor = conn.execute(
            "INSERT INTO users(name,email,password_hash,role,wallet_address) VALUES(?,?,?,?,?)",
            (name, email, password_hash, role, wallet),
        )
        user_ids[email] = cursor.lastrowid

    landlord = user_ids["landlord@smartrent.demo"]
    properties = [
        (landlord, "The Meridian Loft", "Downtown, Austin", "Sunlit loft with skyline views and an open-plan living area.", 1850, 1850, "Loft", 2, "Available"),
        (landlord, "Cedar House", "East Austin", "Quiet modern home with a private garden and covered parking.", 2400, 2400, "House", 3, "Rented"),
        (landlord, "Juniper Studio", "South Lamar, Austin", "Thoughtfully finished studio near cafés and transit.", 1325, 1000, "Studio", 1, "Available"),
    ]
    for prop in properties:
        conn.execute("""INSERT INTO properties(landlord_id,name,location,description,monthly_rent,security_deposit,property_type,bedrooms,status)
                        VALUES(?,?,?,?,?,?,?,?,?)""", prop)
    start = date.today() - timedelta(days=30)
    end = date.today() + timedelta(days=335)
    conn.execute("""INSERT INTO rental_agreements(property_id,landlord_id,tenant_id,monthly_rent,security_deposit,start_date,end_date,duration_months,payment_schedule,status,contract_address)
                    VALUES(2,?,?,?,?,?,?,?,?,?,?)""", (landlord, user_ids["tenant@smartrent.demo"], 2400, 2400, start.isoformat(), end.isoformat(), 12, "Monthly", "Active", "0x4c0a…9f31"))
    conn.execute("INSERT INTO security_deposits(agreement_id,amount,status) VALUES(1,2400,'Held')")
    conn.execute("INSERT INTO payments(agreement_id,property_id,payer_id,amount,payment_type,payment_status) VALUES(1,2,?,2400,'Rent','Completed')", (user_ids["tenant@smartrent.demo"],))
    conn.execute("INSERT INTO notifications(user_id,message) VALUES(?,?)", (landlord, "Cedar House rent payment was recorded."))


def query(sql, params=()):
    with connection() as conn:
        return conn.execute(sql, params).fetchall()


def execute(sql, params=()):
    with connection() as conn:
        cursor = conn.execute(sql, params)
        return cursor.lastrowid
