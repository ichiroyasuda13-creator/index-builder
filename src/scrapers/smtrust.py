from typing import List, Dict, Any
from .base import BaseScraper
from utils.currency import CurrencyConverter
import re

class SMTrustScraper(BaseScraper):
    def extract(self) -> List[Dict[str, Any]]:
        # Step 1: Get list of fund URLs
        self.page.goto("https://www.smtam.jp/fund/fundgroup/24/")
        self.page.wait_for_selector("a[href*='/fund/detail/_id_']")

        fund_links = self.page.evaluate("""() => {
            const links = Array.from(document.querySelectorAll("a[href*='/fund/detail/_id_']"));
            return links.map(a => a.href);
        }""")

        results = []
        converter = CurrencyConverter()

        # Step 2: Visit each detail page
        for link in fund_links:
            try:
                self.page.goto(link)
                # Wait for some content to load
                self.page.wait_for_selector("h1", timeout=5000) 

                data = self.page.evaluate("""() => {
                    const name = document.querySelector("h1") ? document.querySelector("h1").innerText.trim() : "";
                    const bodyText = document.body.innerText;
                    
                    // Ticker
                    let ticker = "";
                    const tickerMatch = bodyText.match(/銘柄コード：(\\d{4})/);
                    if (tickerMatch) {
                        ticker = tickerMatch[1];
                    }
                    
                    // AUM
                    let aum = "";
                    // Look for "純資産総額" followed by number and "億円"
                    // "純資産総額 29.43 億円"
                    const aumMatch = bodyText.match(/純資産総額\\s*([\\d,]+\\.?\\d*)\\s*億円/);
                    if (aumMatch) {
                        aum = aumMatch[1] + "億円";
                    }

                    return {
                        name: name,
                        ticker: ticker,
                        aum_raw: aum
                    };
                }""")

                if data['ticker']:
                    results.append({
                        "code": data['ticker'],
                        "name": data['name'],
                        "aum": converter.normalize_aum(data['aum_raw']),
                        "currency": "JPY",
                        "aum_unit": "JPY"
                    })
                
            except Exception as e:
                print(f"Error scraping {link}: {e}")

        return results
