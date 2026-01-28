from typing import List, Dict, Any
from .base import BaseScraper
from utils.currency import CurrencyConverter
import re

class MAXISScraper(BaseScraper):
    def extract(self) -> List[Dict[str, Any]]:
        self.page.goto("https://maxis.am.mufg.jp/etf_fund/list.html")
        self.page.wait_for_selector(".m-tbl-fund__checkbox")

        data = self.page.evaluate("""() => {
            const results = [];
            const checkboxes = document.querySelectorAll(".m-tbl-fund__checkbox");
            
            checkboxes.forEach(checkbox => {
                try {
                    // The row container seems to be the parent or a close ancestor
                    // Let's assume the parent <li> or <div> contains all the info
                    // Based on typical list structures
                    let row = checkbox.closest('li') || checkbox.closest('div');
                    if (!row) return;

                    const text = row.innerText;
                    
                    // Extract Code
                    const codeMatch = text.match(/銘柄コード：(\d+)/);
                    const code = codeMatch ? codeMatch[1] : "";
                    
                    // Extract Name
                    // Name is usually the first significant text or before "日本経済新聞掲載名"
                    // Let's try to find the text node that looks like a name
                    // Or parse from the full text
                    let name = "";
                    const nameMatch = text.match(/^(.*?)(?=\\n|日本経済新聞掲載名)/);
                    if (nameMatch) {
                        // Cleanup newlines and tags
                        name = nameMatch[0].trim();
                        // Remove "国内株式" etc if they appear at start
                        const lines = name.split('\\n').map(l => l.trim()).filter(l => l);
                        // The name is likely the one that is not a tag like "国内株式"
                        // Heuristic: The longest line? Or the one before "日本経済新聞..."
                        // Let's take the line before "日本経済新聞掲載名" if possible
                        // Actually, let's look at the DOM structure for name
                        // It's a text node.
                    }
                    
                    // Better approach for Name:
                    // Find the text node that is a sibling of the checkbox or close to it
                    // The subagent saw: checkbox -> text -> text -> Name -> ...
                    
                    // Let's try to extract AUM
                    // It's a number, likely at the end or before links
                    // We know the unit is 億円 from header.
                    // Let's look for the number that matches AUM format (e.g. 40,846.09)
                    // It might be the last number in the row text?
                    
                    // Let's return the raw text for Python to parse if JS is too hard
                    results.push({
                        raw_text: text,
                        code: code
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
            text = item['raw_text']
            code = item['code']
            
            # Parse Name
            # "ＭＡＸＩＳ トピックス上場投信\n日本経済新聞掲載名：ＭＸトピクス"
            # Name is likely the line before "日本経済新聞掲載名"
            name = ""
            lines = [l.strip() for l in text.split('\n') if l.strip()]
            for i, line in enumerate(lines):
                if "日本経済新聞掲載名" in line:
                    if i > 0:
                        name = lines[i-1]
                    break
            if not name:
                # Fallback: find the line with "ＭＡＸＩＳ" or similar
                for line in lines:
                    if "ＭＡＸＩＳ" in line or "MAXIS" in line:
                        name = line
                        break
            
            # Parse AUM
            # Look for numbers. The AUM is usually a large number.
            # The subagent saw "40,846.09" as AUM.
            # And "350,626" (maybe price?).
            # Usually AUM is larger or has specific position.
            # Let's assume AUM is the one with "億円" implied.
            # Since we don't have the unit in the text, we have to guess based on position or value.
            # Or maybe the text has "純資産" somewhere?
            # If not, we might need to rely on the order.
            # Subagent: "The last number before the links for '最新月報'"
            # Let's look for "最新月報" in the text lines, and take the number before it.
            
            aum_raw = ""
            for i, line in enumerate(lines):
                if "最新月報" in line:
                    # Look at previous lines for a number
                    for j in range(i-1, -1, -1):
                        candidate = lines[j].replace(",", "").replace(".", "")
                        if candidate.isdigit():
                            aum_raw = lines[j] + "億円" # Add unit as it's in header
                            break
                    break
            
            # If still not found, try to find the last number in the block
            if not aum_raw:
                # Find all numbers
                nums = re.findall(r'[\d,]+\.?\d*', text)
                if nums:
                    # Heuristic: AUM is likely one of them.
                    pass

            formatted_data.append({
                "code": code,
                "name": name,
                "aum": converter.normalize_aum(aum_raw),
                "currency": "JPY",
                "aum_unit": "JPY"
            })

        return formatted_data
