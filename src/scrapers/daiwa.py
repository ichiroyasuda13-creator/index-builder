from typing import List, Dict, Any
from .base import BaseScraper
from utils.currency import CurrencyConverter
import re

class DaiwaScraper(BaseScraper):
    def extract(self) -> List[Dict[str, Any]]:
        self.page.goto("https://www.daiwa-am.co.jp/etf/funds/")
        self.page.wait_for_selector(".etf_product_name")

        data = self.page.evaluate("""() => {
            const results = [];
            // The structure is text nodes and links.
            // We can iterate over all elements in the main container or just find the name links
            // and look backwards for ticker and forwards for AUM.
            
            const nameLinks = document.querySelectorAll("a.etf_product_name");
            
            nameLinks.forEach(link => {
                try {
                    const name = link.innerText.trim();
                    
                    // Ticker is in the previous text node
                    let ticker = "";
                    let prev = link.previousSibling;
                    while (prev) {
                        if (prev.nodeType === 3 && prev.textContent.trim()) {
                            const text = prev.textContent.trim();
                            // Check if it looks like a ticker (4 digits)
                            if (/^\\d{4}[A-Z]?$/.test(text)) {
                                ticker = text;
                                break;
                            }
                        }
                        prev = prev.previousSibling;
                    }
                    
                    if (!ticker) return; // Not a valid row
                    
                    // AUM is in following text nodes
                    // Look for "億円"
                    let aum = "";
                    let next = link.nextSibling;
                    while (next) {
                        if (next.nodeType === 3) {
                            const text = next.textContent.trim();
                            if (text.includes("億円")) {
                                // Extract the number before "億円"
                                // "3,555 円 +71 円 （+2.03%） 128,699.24 億円"
                                // We want 128,699.24 億円
                                const match = text.match(/([\\d,]+\\.?\\d*)\\s*億円/);
                                if (match) {
                                    aum = match[0]; // Include unit
                                } else {
                                    // Maybe just the text itself if it's clean
                                    aum = text;
                                }
                                break;
                            }
                        } else if (next.tagName === 'A' && next.classList.contains('etf_product_name')) {
                            // Hit next row
                            break;
                        }
                        next = next.nextSibling;
                    }

                    results.push({
                        code: ticker,
                        name: name,
                        aum_raw: aum,
                        currency: "JPY",
                        aum_unit: "JPY"
                    });
                } catch (e) {
                    console.error(e);
                }
            });
            return results;
        }""")

        converter = CurrencyConverter()
        formatted_data = []
        
        for item in data:
            formatted_data.append({
                "code": item['code'],
                "name": item['name'],
                "aum": converter.normalize_aum(item['aum_raw']),
                "currency": "JPY",
                "aum_unit": "JPY"
            })

        return formatted_data
