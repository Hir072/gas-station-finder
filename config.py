"""
config.py
Configuration for OpenVan.camp fuel price app (KRW display).
"""
import os

API_BASE = "https://openvan.camp"
API_FUEL_PRICES = f"{API_BASE}/api/fuel/prices"
API_CURRENCY_RATES = f"{API_BASE}/api/currency/rates"

SOURCE_TAG = "gas-station-finder-assignment"
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fuel_prices.db")

# Fallback EUR -> KRW exchange rate (used if API currency endpoint fails)
FALLBACK_EUR_TO_KRW = 1480.0

FUEL_TYPES = {
    "Gasoline": "gasoline",
    "Diesel": "diesel",
    "LPG": "lpg",
    "E85": "e85",
}

COUNTRIES = {
    # East Asia
    "South Korea": "KR", "Japan": "JP", "China": "CN", "Taiwan": "TW", "Hong Kong": "HK",
    # South Asia
    "Nepal": "NP", "India": "IN", "Pakistan": "PK", "Bangladesh": "BD", "Sri Lanka": "LK",
    # Southeast Asia
    "Thailand": "TH", "Vietnam": "VN", "Indonesia": "ID", "Malaysia": "MY",
    "Philippines": "PH", "Singapore": "SG",
    # North America
    "United States": "US", "Canada": "CA", "Mexico": "MX",
    # South America
    "Brazil": "BR", "Argentina": "AR", "Chile": "CL", "Colombia": "CO", "Peru": "PE",
    # Europe
    "United Kingdom": "GB", "Germany": "DE", "France": "FR", "Italy": "IT",
    "Spain": "ES", "Netherlands": "NL", "Belgium": "BE", "Switzerland": "CH",
    "Austria": "AT", "Sweden": "SE", "Norway": "NO", "Denmark": "DK",
    "Poland": "PL", "Czechia": "CZ", "Greece": "GR", "Portugal": "PT",
    "Ireland": "IE", "Finland": "FI",
    # Middle East
    "Saudi Arabia": "SA", "United Arab Emirates": "AE", "Israel": "IL", "Turkey": "TR",
    # Africa
    "South Africa": "ZA", "Egypt": "EG", "Nigeria": "NG", "Kenya": "KE", "Morocco": "MA",
    # Oceania
    "Australia": "AU", "New Zealand": "NZ",
}

ATTRIBUTION_TEXT = "Data: OpenVan.camp (CC BY 4.0)"
ATTRIBUTION_URL = "https://openvan.camp/"
APP_TITLE = "Global Fuel Price Terminal (KRW)"