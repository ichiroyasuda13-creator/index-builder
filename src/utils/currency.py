import re
import requests
from typing import Tuple, Optional

class CurrencyConverter:
    def __init__(self):
        self.rates = self._fetch_rates()

    def _fetch_rates(self) -> dict:
        # For now, use a hardcoded rate or a free API. 
        # Using a placeholder for demonstration. In production, use a real API key.
        # Example: https://open.er-api.com/v6/latest/USD
        try:
            response = requests.get("https://open.er-api.com/v6/latest/USD")
            data = response.json()
            return data.get("rates", {"JPY": 150.0}) # Fallback
        except:
            return {"JPY": 150.0}

    def normalize_aum(self, aum_str: str) -> Optional[float]:
        """
        Converts AUM string (e.g. '100億円', '500百万円') to a float value in the original currency.
        """
        if not aum_str:
            return None
            
        # Remove commas and spaces
        clean_str = aum_str.replace(",", "").replace(" ", "").strip()
        
        # Japanese units
        if "億円" in clean_str:
            val = float(re.search(r"([\d\.]+)", clean_str).group(1))
            return val * 100_000_000
        elif "百万円" in clean_str:
            val = float(re.search(r"([\d\.]+)", clean_str).group(1))
            return val * 1_000_000
        elif "兆円" in clean_str:
            val = float(re.search(r"([\d\.]+)", clean_str).group(1))
            return val * 1_000_000_000_000
            
        # Try to parse raw number
        try:
            return float(clean_str)
        except ValueError:
            return None

    def convert_to_jpy(self, amount: float, currency: str) -> float:
        if currency == "JPY":
            return amount
        # Convert to USD first then to JPY (if base is USD)
        # rates are based on USD: 1 USD = x JPY, 1 USD = y EUR
        # amount EUR -> amount / y * x = JPY
        usd_rate = self.rates.get(currency, 1.0)
        jpy_rate = self.rates.get("JPY", 150.0)
        
        amount_in_usd = amount / usd_rate
        return amount_in_usd * jpy_rate

    def convert_to_usd(self, amount: float, currency: str) -> float:
        if currency == "USD":
            return amount
        usd_rate = self.rates.get(currency, 1.0) # This logic assumes rates are 1 USD = x CUR
        # Actually open.er-api returns 1 USD = x CUR.
        # So to get USD from CUR: amount / x
        return amount / usd_rate
