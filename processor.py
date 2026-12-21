"""
processor.py
SQLite persistence and sorting for fuel price data (KRW display).
"""
import sqlite3
from config import DB_PATH


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fuel_prices (
            country_code TEXT,
            country_name TEXT,
            region TEXT,
            fuel_type TEXT,
            price_eur REAL,
            price_krw REAL,
            currency TEXT,
            unit TEXT,
            fetched_at TEXT,
            sources TEXT,
            is_excluded INTEGER,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (country_code, fuel_type)
        )
    """)
    conn.commit()
    conn.close()


def save_prices(records: list[dict]) -> int:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    count = 0
    for r in records:
        cursor.execute("""
            INSERT INTO fuel_prices (
                country_code, country_name, region, fuel_type,
                price_eur, price_krw, currency, unit, fetched_at, sources, is_excluded
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(country_code, fuel_type) DO UPDATE SET
                country_name = excluded.country_name,
                region = excluded.region,
                price_eur = excluded.price_eur,
                price_krw = excluded.price_krw,
                currency = excluded.currency,
                unit = excluded.unit,
                fetched_at = excluded.fetched_at,
                sources = excluded.sources,
                is_excluded = excluded.is_excluded,
                updated_at = CURRENT_TIMESTAMP
        """, (
            r["country_code"], r["country_name"], r.get("region", ""),
            r["fuel_type"], r["price_eur"], r.get("price_krw", 0.0),
            r["currency"], r["unit"], r.get("fetched_at", ""),
            r.get("sources", ""), 1 if r.get("is_excluded") else 0,
        ))
        count += 1
    conn.commit()
    conn.close()
    return count


def get_prices(fuel_type: str = None, sort_by: str = "price_krw",
               ascending: bool = True) -> list[dict]:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    allowed_sort = {"price_krw", "price_eur", "country_name", "region"}
    sort_col = sort_by if sort_by in allowed_sort else "price_krw"
    order = "ASC" if ascending else "DESC"
    query = "SELECT * FROM fuel_prices"
    params = []
    if fuel_type:
        query += " WHERE fuel_type = ?"
        params.append(fuel_type)
    query += f" ORDER BY {sort_col} {order}"
    cursor.execute(query, params)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def clear_prices() -> int:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM fuel_prices")
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted