from typing import List, Dict, Any
from .base import BaseScraper
from utils.currency import CurrencyConverter
import re

class NextFundsScraper(BaseScraper):
    def extract(self) -> List[Dict[str, Any]]:
        self.page.goto("https://nextfunds.jp/lineup/")
        self.page.wait_for_selector("label")

        data = self.page.evaluate("""() => {
            const results = [];
            const labels = document.querySelectorAll("label");
            
            labels.forEach(label => {
                try {
                    // Check if this label starts a row (followed by ticker text)
                    const tickerNode = label.nextSibling;
                    if (!tickerNode || tickerNode.nodeType !== 3) return;
                    
                    const ticker = tickerNode.textContent.trim();
                    if (!/^\\d+[A-Z]?$/.test(ticker)) return; // Simple ticker validation
                    
                    const nameLink = label.nextElementSibling;
                    const name = nameLink ? nameLink.innerText.trim() : "";
                    
                    // Find AUM
                    // Traverse siblings to find the AUM value
                    // It's usually a large number before a percentage (Trust Fee)
                    let aum = "";
                    let currentNode = nameLink.nextSibling;
                    let foundTrustFee = false;
                    
                    // Collect text nodes to analyze
                    let siblingTexts = [];
                    while (currentNode) {
                        if (currentNode.nodeType === 3) {
                            const text = currentNode.textContent.trim();
                            if (text) siblingTexts.push(text);
                        } else if (currentNode.tagName === 'LABEL') {
                            // Next row started
                            break; 
                        }
                        currentNode = currentNode.nextSibling;
                    }
                    
                    // Analyze collected texts
                    // Expected sequence: ..., Trading Unit, AUM, Trust Fee (%)
                    // Trust fee usually has '%'
                    // AUM is the number before it
                    
                    for (let i = 0; i < siblingTexts.length; i++) {
                        if (siblingTexts[i].includes("%")) {
                            // Found trust fee, previous number might be AUM
                            if (i > 0) {
                                aum = siblingTexts[i-1];
                            }
                            break;
                        }
                    }
                    
                    // Fallback: if no %, look for large number with commas
                    if (!aum) {
                         for (let i = 0; i < siblingTexts.length; i++) {
                            if (/^[\\d,]+\\.?\\d*$/.test(siblingTexts[i]) && siblingTexts[i].length > 3) {
                                // Potential AUM
                                aum = siblingTexts[i];
                                // Don't break immediately, might be trading unit. 
                                // But usually AUM is larger or comes later.
                                // Let's assume the last large number before % is AUM.
                            }
                         }
                    }

                    results.push({
                        code: ticker,
                        name: name,
                        aum_raw: aum,
                        currency: "JPY",
                        aum_unit: "JPY" // Header says 億円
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
            # Append unit "億円" if not present, as header says so
            aum_str = item['aum_raw']
            if aum_str and "円" not in aum_str:
                aum_str += "億円"
                
            formatted_data.append({
                "code": item['code'],
                "name": item['name'],
                "aum": converter.normalize_aum(aum_str),
                "currency": "JPY",
                "aum_unit": "JPY"
            })

        return formatted_data
