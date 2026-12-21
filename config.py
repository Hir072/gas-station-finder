"""
config.py
Configuration for OpenVan.camp fuel price app.
"""
import os

API_BASE = "https://openvan.camp"
API_FUEL_PRICES = f"{API_BASE}/api/fuel/prices"
API_CURRENCY_RATES = f"{API_BASE}/api/currency/rates"

SOURCE_TAG = "gas-station-finder-assignment"
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fuel_prices.db")

FUEL_TYPES = {
    "Gasoline": "gasoline",
    "Diesel": "diesel",
    "LPG": "lpg",
    "E85": "e85",
}

COUNTRIES = {
    "South Korea": "KR",
    "Nepal": "NP",
    "Japan": "JP",
    "China": "CN",
    "United States": "US",
    "Germany": "DE",
    "France": "FR",
    "United Kingdom": "GB",
    "India": "IN",
    "Thailand": "TH",
}

ATTRIBUTION_TEXT = "Data: OpenVan.camp (CC BY 4.0)"
ATTRIBUTION_URL = "https://openvan.camp/"
APP_TITLE = "Global Fuel Price Terminal"