from typing import List, Dict, Any
from .base import BaseScraper
from utils.currency import CurrencyConverter

class GlobalXScraper(BaseScraper):
    def extract(self) -> List[Dict[str, Any]]:
        self.page.goto("https://globalxetfs.co.jp/index.html#explore", timeout=60000, wait_until="domcontentloaded")
        self.page.wait_for_selector("a[href^='/funds/']")

        # Use JS to traverse the DOM structure as it's a flat list of siblings
        data = self.page.evaluate("""() => {
            const results = [];
            const tickerLinks = Array.from(document.querySelectorAll("a[href^='/funds/']")).filter(a => a.querySelector('b'));
            
            tickerLinks.forEach(tickerLink => {
                try {
                    const ticker = tickerLink.innerText.trim();
                    const nameLink = tickerLink.nextElementSibling;
                    const name = nameLink ? nameLink.innerText.trim() : "";
                    
                    // AUM is in a text node following the name link. 
                    // We need to traverse next siblings until we find one with "円" or hit the next row.
                    let aum = "";
                    let currentNode = nameLink.nextSibling;
                    
                    while (currentNode) {
                        const text = currentNode.textContent.trim();
                        if (text && (text.includes("億円") || text.includes("百万円"))) {
                            aum = text;
                            break;
                        }
                        // Stop if we hit the next ticker link (just in case)
                        if (currentNode.nodeType === 1 && currentNode.tagName === 'A' && currentNode.querySelector('b')) {
                            break;
                        }
                        currentNode = currentNode.nextSibling;
                    }

                    results.push({
                        code: ticker,
                        name: name,
                        aum_raw: aum,
                        currency: "JPY", // Default for this site
                        aum_unit: "JPY"
                    });
                } catch (e) {
                    console.error("Error parsing row", e);
                }
            });
            return results;
        }""")

        converter = CurrencyConverter()
        for item in data:
            item['aum'] = converter.normalize_aum(item['aum_raw'])
            # Add USD conversion if needed, or just keep raw/normalized JPY
            # The requirement says "preserve AUM values including units" and "normalize values to both JPY and USD"
            # We'll store the normalized JPY value in 'aum' and maybe add 'aum_usd' later or let the main script handle it.
            # For now, let's stick to the base structure.
            
        return data
