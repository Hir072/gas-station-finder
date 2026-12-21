"""
collector.py
Fetches fuel price data from OpenVan.camp API and converts EUR -> KRW.
"""
import requests
from config import (
    API_FUEL_PRICES, API_CURRENCY_RATES, SOURCE_TAG, FALLBACK_EUR_TO_KRW
)


def fetch_all_fuel_prices() -> dict:
    params = {"source": SOURCE_TAG}
    headers = {"Accept": "application/json"}
    try:
        resp = requests.get(API_FUEL_PRICES, params=params, headers=headers, timeout=20)
        resp.raise_for_status()
        payload = resp.json()
        if payload.get("success"):
            return payload.get("data", {})
        print(f"[collector] API failure: {payload.get('error')}")
        return {}
    except Exception as e:
        print(f"[collector] Request failed: {e}")
        return {}


def fetch_currency_rates() -> dict:
    params = {"source": SOURCE_TAG}
    headers = {"Accept": "application/json"}
    try:
        resp = requests.get(API_CURRENCY_RATES, params=params, headers=headers, timeout=15)
        resp.raise_for_status()
        payload = resp.json()
        if payload.get("success"):
            return payload.get("rates", {})
        return {}
    except Exception as e:
        print(f"[collector] Currency request failed: {e}")
        return {}


def fetch_eur_to_krw_rate() -> float:
    """
    Get EUR -> KRW exchange rate.
    OpenVan returns rates relative to EUR (1 EUR = rates['KRW'] KRW).
    Falls back to FALLBACK_EUR_TO_KRW if unavailable.
    """
    rates = fetch_currency_rates()
    krw = rates.get("KRW")
    if krw and krw > 0:
        return float(krw)
    return FALLBACK_EUR_TO_KRW


def _normalize_price_eur(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if v <= 0:
        return None
    while v > 6.5:
        v /= 100.0
    return round(v, 4)


def extract_country_prices(all_data: dict, country_codes: list[str],
                           fuel_type: str = "gasoline",
                           eur_to_krw: float = FALLBACK_EUR_TO_KRW) -> list[dict]:
    """
    Extract prices and convert to KRW.
    Stores both price_eur (raw) and price_krw (display currency).
    """
    results = []
    for code in country_codes:
        country = all_data.get(code)
        if not country:
            continue
        prices = country.get("prices", {})
        raw_price = prices.get(fuel_type)
        price_eur = _normalize_price_eur(raw_price)
        if price_eur is None:
            continue

        price_krw = round(price_eur * eur_to_krw, 1)
        currencies = country.get("currencies", {})
        currency = currencies.get(fuel_type) or country.get("currency", "EUR")

        results.append({
            "country_code": code,
            "country_name": country.get("country_name", code),
            "region": country.get("region", ""),
            "price_eur": price_eur,
            "price_krw": price_krw,
            "currency": currency,
            "unit": country.get("unit", "liter"),
            "fuel_type": fuel_type,
            "fetched_at": country.get("fetched_at", ""),
            "sources": ", ".join(country.get("sources", [])),
            "is_excluded": bool(country.get("is_excluded", False)),
        })
    return results