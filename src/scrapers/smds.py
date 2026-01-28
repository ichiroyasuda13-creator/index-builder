from typing import List, Dict, Any
from .base import BaseScraper
from utils.currency import CurrencyConverter
import re

class SMDSScraper(BaseScraper):
    def extract(self) -> List[Dict[str, Any]]:
        self.page.goto("https://www.smd-am.co.jp/fund/etf/")
        self.page.wait_for_selector(".sw-fund-Table_Link")

        data = self.page.evaluate("""() => {
            const results = [];
            const links = document.querySelectorAll("a.sw-fund-Table_Link.gtm_fund_detail");
            
            links.forEach(link => {
                try {
                    const name = link.innerText.trim();
                    
                    // Ticker is in the next text node
                    let ticker = "";
                    let next = link.nextSibling;
                    while (next) {
                        if (next.nodeType === 3) {
                            const text = next.textContent.trim();
                            if (text.includes("銘柄コード：")) {
                                const match = text.match(/銘柄コード：(\\w+)/);
                                if (match) ticker = match[1];
                                break;
                            }
                        } else if (next.tagName === 'A') {
                            // Hit next link, stop
                            break;
                        }
                        next = next.nextSibling;
                    }
                    
                    // AUM is further down in siblings
                    // It's a number before "分配金" or just a number in the sequence
                    // The subagent saw: Name -> Ticker -> ... -> AUM -> ... -> Dividend
                    // Let's traverse siblings and collect text
                    let aum = "";
                    let currentNode = link.nextSibling;
                    let siblingTexts = [];
                    
                    while (currentNode) {
                        if (currentNode.nodeType === 3) {
                            const text = currentNode.textContent.trim();
                            if (text) siblingTexts.push(text);
                        } else if (currentNode.tagName === 'A' && currentNode.classList.contains('sw-fund-Table_Link')) {
                            break; // Next row
                        }
                        currentNode = currentNode.nextSibling;
                    }
                    
                    // Analyze collected texts
                    // "銘柄コード：349A", "基準価額", "10,000", "+2.11", "829", "-" (Dividend?)
                    // Unit is 百万円 from header
                    // AUM is likely the number that is NOT the price (usually smaller or larger depending on unit)
                    // Price is around 10,000. AUM is 829 (million yen) = 8.29 billion yen.
                    // Or maybe 829 is price change? No, +2.11 is change.
                    // Let's assume AUM is the number after the percentage change.
                    
                    for (let i = 0; i < siblingTexts.length; i++) {
                        if (siblingTexts[i].includes("%") || siblingTexts[i].includes("％")) {
                            // Found percentage change
                            // Next number might be AUM
                            if (i + 1 < siblingTexts.length) {
                                // Check if next is a number
                                if (/^[\\d,]+$/.test(siblingTexts[i+1])) {
                                    aum = siblingTexts[i+1];
                                }
                            }
                            break;
                        }
                    }

                    results.push({
                        code: ticker,
                        name: name,
                        aum_raw: aum,
                        currency: "JPY",
                        aum_unit: "JPY" // Header says 百万円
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
            aum_str = item['aum_raw']
            if aum_str:
                aum_str += "百万円" # Add unit from header
                
            formatted_data.append({
                "code": item['code'],
                "name": item['name'],
                "aum": converter.normalize_aum(aum_str),
                "currency": "JPY",
                "aum_unit": "JPY"
            })

        return formatted_data
