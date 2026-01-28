from playwright.sync_api import Page
from scrapers.base import BaseScraper
import re

class JAAssetScraper(BaseScraper):
    def __init__(self, page: Page):
        super().__init__(page)
        self.url = "https://www.ja-asset.co.jp/etf/index"

    def extract(self):
        self.page.goto(self.url)
        self.page.wait_for_selector("table")

        etfs = []
        # The table with ETF list. 
        rows = self.page.locator("table tr").all()

        # Skip header row (assuming first row is header)
        if not rows:
            return []

        # Identify column indices from header
        header_cells = rows[0].locator("th").all()
        if not header_cells:
             header_cells = rows[0].locator("td").all()
        
        col_map = {}
        for i, th in enumerate(header_cells):
            header_text = th.text_content().strip()
            if "コード" in header_text:
                col_map["ticker"] = i
            elif "ファンド名" in header_text or "銘柄名" in header_text:
                col_map["name"] = i
            elif "純資産" in header_text:
                col_map["aum"] = i

        # Iterate over data rows
        for row in rows[1:]:
            try:
                cells = row.locator("td").all()
                if not cells:
                    continue
                
                ticker = None
                name = None
                aum = None
                
                if "ticker" in col_map and len(cells) > col_map["ticker"]:
                    ticker = cells[col_map["ticker"]].text_content().strip()
                
                if "name" in col_map and len(cells) > col_map["name"]:
                    name_cell = cells[col_map["name"]]
                    name = name_cell.text_content().strip()
                    # Clean up name if it has newlines or extra spaces
                    name = re.sub(r'\s+', ' ', name)
                
                if "aum" in col_map and len(cells) > col_map["aum"]:
                    aum_raw = cells[col_map["aum"]].text_content().strip()
                    # Remove commas and non-numeric chars except decimal
                    aum = re.sub(r'[^\d.]', '', aum_raw)

                if ticker and name:
                     etfs.append({
                        "ticker": ticker,
                        "name": name,
                        "aum": aum + " 億円" if aum else "N/A",
                        "currency": "JPY"
                    })

            except Exception as e:
                print(f"Error extracting row: {e}")
                continue

        return etfs
