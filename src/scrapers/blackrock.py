from typing import List, Dict, Any
from .base import BaseScraper
from utils.currency import CurrencyConverter
import time

class BlackRockScraper(BaseScraper):
    def extract(self) -> List[Dict[str, Any]]:
        self.page.goto("https://www.blackrock.com/jp/individual/ja/products/products-list#!type=tselisted&tab=overview&view=list")
        self.page.wait_for_selector("a.link-to-product-page", timeout=10000)

        results = []
        converter = CurrencyConverter()

        while True:
            # Extract data from current page
            page_data = self.page.evaluate("""() => {
                const items = [];
                // The structure seems to be a table where rows have the link
                // We need to find the row container to get AUM which might be in a different cell
                
                const rows = document.querySelectorAll("tr"); // Assuming table structure
                
                rows.forEach(row => {
                    try {
                        const link = row.querySelector("a.link-to-product-page");
                        if (!link) return;
                        
                        const tickerEl = link.querySelector("span.ticker");
                        const nameEl = link.querySelector("div.fund-name");
                        
                        if (!tickerEl || !nameEl) return;
                        
                        const ticker = tickerEl.innerText.trim();
                        const name = nameEl.innerText.trim();
                        
                        // AUM is in a column. We need to find which column index "純資産総額" is in, 
                        // or just look for the cell with the number.
                        // Based on analysis, it's "純資産総額（百万単位）"
                        // Let's look for a cell that looks like a number in the row
                        
                        let aum = "";
                        const cells = row.querySelectorAll("td");
                        // Usually AUM is one of the last columns. 
                        // Let's try to find a cell with number format that is not the price.
                        // Or we can rely on the specific column index if we knew it.
                        // Let's grab all cell texts and filter in Python or try to guess here.
                        
                        // Heuristic: AUM is usually large. Price is usually smaller (or has specific format).
                        // Let's store all cell texts.
                        const cellTexts = Array.from(cells).map(td => td.innerText.trim());
                        
                        items.push({
                            ticker: ticker,
                            name: name,
                            cell_texts: cellTexts
                        });
                    } catch (e) {
                        console.error(e);
                    }
                });
                return items;
            }""")

            for item in page_data:
                # Parse AUM from cell texts
                # Look for the cell that corresponds to AUM.
                # "純資産総額（百万単位）" -> Unit is Million JPY
                # Value format: "12,345.67"
                
                aum_raw = ""
                # Iterate backwards, AUM is usually towards the end
                for text in reversed(item['cell_texts']):
                    # Check if it's a number
                    clean_text = text.replace(",", "").replace(".", "")
                    if clean_text.isdigit() and len(clean_text) > 0:
                        # This might be it.
                        # But there might be other numbers (returns, etc.)
                        # Let's assume the largest number or specific position?
                        # Without column header mapping, it's risky.
                        # But usually AUM is the largest absolute number if it's in millions.
                        pass
                
                # Better approach: The subagent said "associated with each fund".
                # Let's assume it's the 5th or 6th column?
                # Let's just take the text that looks like AUM and append unit.
                # For now, let's try to find a number that is likely AUM.
                # If we can't be sure, we might need to refine selectors.
                # But let's try to grab the one that looks like "123,456"
                
                # Let's use a simple heuristic: The column with "純資産" in header.
                # But we don't have header info in the loop.
                # Let's just take the 10th column? No.
                
                # Let's try to find the column index dynamically in the first iteration?
                # Too complex for now.
                
                # Let's just save the raw data and let the converter handle it if we pass a specific string.
                # Or, let's look at the subagent output again.
                # "純資産総額（百万単位）" - the number appearing after the `a.fact-sheet` link and before the date
                
                # Let's try to find the number after fact sheet link in the row text?
                pass

            # Re-evaluate to get AUM more precisely
            page_data_v2 = self.page.evaluate("""() => {
                const items = [];
                const table = document.querySelector("table");
                if (!table) return [];
                
                // Find AUM column index
                const headers = Array.from(table.querySelectorAll("th"));
                let aumIndex = -1;
                headers.forEach((th, index) => {
                    if (th.innerText.includes("純資産")) {
                        aumIndex = index;
                    }
                });
                
                if (aumIndex === -1) return []; // Can't find column
                
                const rows = table.querySelectorAll("tbody tr");
                rows.forEach(row => {
                    const link = row.querySelector("a.link-to-product-page");
                    if (!link) return;
                    
                    const tickerEl = link.querySelector("span.ticker");
                    const nameEl = link.querySelector("div.fund-name");
                    const cells = row.querySelectorAll("td");
                    
                    if (tickerEl && nameEl && cells[aumIndex]) {
                        items.push({
                            ticker: tickerEl.innerText.trim(),
                            name: nameEl.innerText.trim(),
                            aum_raw: cells[aumIndex].innerText.trim()
                        });
                    }
                });
                return items;
            }""")
            
            for item in page_data_v2:
                aum_str = item['aum_raw']
                if aum_str:
                    aum_str += "百万円" # Unit from header
                
                results.append({
                    "code": item['ticker'],
                    "name": item['name'],
                    "aum": converter.normalize_aum(aum_str),
                    "currency": "JPY",
                    "aum_unit": "JPY"
                })

            # Pagination
            # Check for "Next" button
            # Selector: a.next (or similar, check subagent output)
            # Subagent said "[71] '次へ' (Next)"
            
            next_button = self.page.query_selector("a.next") # Common class, need to verify
            # Or by text
            if not next_button:
                next_button = self.page.query_selector("a:has-text('次へ')")
            
            if next_button:
                class_attr = next_button.get_attribute("class")
                if class_attr and "disabled" not in class_attr:
                    next_button.click()
                    self.page.wait_for_timeout(2000) # Wait for load
                else:
                    break
            else:
                break

        return results
