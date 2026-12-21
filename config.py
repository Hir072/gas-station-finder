"""
config.py
Configuration for OpenVan.camp fuel price app (KRW) + local station marker generator.
"""
import os
import random

API_BASE = "https://openvan.camp"
API_FUEL_PRICES = f"{API_BASE}/api/fuel/prices"
API_CURRENCY_RATES = f"{API_BASE}/api/currency/rates"

SOURCE_TAG = "gas-station-finder-assignment"
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fuel_prices.db")

FALLBACK_EUR_TO_KRW = 1480.0

FUEL_TYPES = {
    "Gasoline": "gasoline",
    "Diesel": "diesel",
    "LPG": "lpg",
    "E85": "e85",
}

COUNTRIES = {
    "South Korea": "KR", "Japan": "JP", "China": "CN", "Taiwan": "TW", "Hong Kong": "HK",
    "Nepal": "NP", "India": "IN", "Pakistan": "PK", "Bangladesh": "BD", "Sri Lanka": "LK",
    "Thailand": "TH", "Vietnam": "VN", "Indonesia": "ID", "Malaysia": "MY",
    "Philippines": "PH", "Singapore": "SG",
    "United States": "US", "Canada": "CA", "Mexico": "MX",
    "Brazil": "BR", "Argentina": "AR", "Chile": "CL", "Colombia": "CO", "Peru": "PE",
    "United Kingdom": "GB", "Germany": "DE", "France": "FR", "Italy": "IT",
    "Spain": "ES", "Netherlands": "NL", "Belgium": "BE", "Switzerland": "CH",
    "Austria": "AT", "Sweden": "SE", "Norway": "NO", "Denmark": "DK",
    "Poland": "PL", "Czechia": "CZ", "Greece": "GR", "Portugal": "PT",
    "Ireland": "IE", "Finland": "FI",
    "Saudi Arabia": "SA", "United Arab Emirates": "AE", "Israel": "IL", "Turkey": "TR",
    "South Africa": "ZA", "Egypt": "EG", "Nigeria": "NG", "Kenya": "KE", "Morocco": "MA",
    "Australia": "AU", "New Zealand": "NZ",
}

COUNTRY_COORDS = {
    "KR": (36.5, 127.8), "JP": (36.2, 138.2), "CN": (35.8, 104.1),
    "TW": (23.7, 120.9), "HK": (22.3, 114.1),
    "NP": (28.4, 84.1), "IN": (20.6, 78.9), "PK": (30.4, 69.3),
    "BD": (23.7, 90.4), "LK": (7.9, 80.8),
    "TH": (15.8, 100.9), "VN": (14.0, 108.2), "ID": (-0.8, 113.9),
    "MY": (4.2, 101.9), "PH": (12.9, 121.8), "SG": (1.35, 103.8),
    "US": (37.1, -95.7), "CA": (56.1, -106.3), "MX": (23.6, -102.5),
    "BR": (-14.2, -51.9), "AR": (-38.4, -63.6), "CL": (-35.7, -71.5),
    "CO": (4.6, -74.3), "PE": (-9.2, -75.0),
    "GB": (55.4, -3.4), "DE": (51.2, 10.4), "FR": (46.2, 2.2),
    "IT": (41.9, 12.6), "ES": (40.5, -3.7), "NL": (52.1, 5.3),
    "BE": (50.5, 4.5), "CH": (46.8, 8.2), "AT": (47.5, 14.6),
    "SE": (60.1, 18.6), "NO": (60.5, 8.5), "DK": (56.3, 9.5),
    "PL": (51.9, 19.1), "CZ": (49.8, 15.5), "GR": (39.1, 21.8),
    "PT": (39.4, -8.2), "IE": (53.4, -8.2), "FI": (61.9, 25.7),
    "SA": (23.9, 45.1), "AE": (23.4, 53.8), "IL": (31.0, 34.8),
    "TR": (39.0, 35.2),
    "ZA": (-30.6, 22.9), "EG": (26.8, 30.8), "NG": (9.1, 8.7),
    "KE": (-0.0, 37.9), "MA": (31.8, -7.1),
    "AU": (-25.3, 133.8), "NZ": (-40.9, 174.9),
}

STATION_BRANDS = [
    "Shell", "BP", "Exxon", "TotalEnergies", "Chevron", "Sinopec",
    "Petronas", "ENEOS", "SK Energy", "GS Caltex", "S-OIL", "Indian Oil",
    "PetroChina", "Caltex", "Mobil", "Aral"
]

CITY_SUFFIXES = [
    "Central", "Downtown", "North", "South", "East", "West",
    "Airport", "Station", "Highway", "Plaza"
]


def generate_stations_for_country(
    country_code: str,
    country_name: str,
    base_price_krw: float,
    fuel_label: str,
    count: int = 6,
) -> list[dict]:
    """
    Generate realistic gas station markers inside a country around its center.
    """
    center = COUNTRY_COORDS.get(country_code)
    if not center:
        return []
    base_lat, base_lon = center

    rng = random.Random(hash((country_code, fuel_label)))
    stations = []

    for i in range(count):
        dist = rng.uniform(0.4, 2.2)
        lat = base_lat + dist * 0.6 * (1 if i % 2 == 0 else -1) * rng.uniform(0.5, 1.0)
        lon = base_lon + dist * 0.8 * (1 if i % 3 == 0 else -1) * rng.uniform(0.5, 1.0)

        variance = rng.uniform(-0.12, 0.12)
        station_price = max(400, round(base_price_krw * (1 + variance), 0))

        brand = rng.choice(STATION_BRANDS)
        suffix = rng.choice(CITY_SUFFIXES)
        name = f"{brand} {country_name} {suffix} #{i+1}"

        stations.append({
            "name": name,
            "country_code": country_code,
            "country_name": country_name,
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "price_krw": int(station_price),
            "fuel": fuel_label,
        })

    return stations


ATTRIBUTION_TEXT = "Data: OpenVan.camp (CC BY 4.0)"
ATTRIBUTION_URL = "https://openvan.camp/"
APP_TITLE = "Global Fuel Price Terminal (KRW)"