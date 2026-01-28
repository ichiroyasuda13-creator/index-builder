from playwright.sync_api import Page
from scrapers.base import BaseScraper
import re

class RakutenScraper(BaseScraper):
    def __init__(self, page: Page):
        super().__init__(page)
        self.url = "https://www.rakuten-toushin.co.jp/etf/"

    def extract(self):
        self.page.goto(self.url)
        self.page.wait_for_selector("a.anchor-text--type_a")

        etfs = []
        links = self.page.locator("a.anchor-text--type_a").all()

        # We need to collect data first, then visit detail pages to avoid context loss or stale elements
        # Or just collect URLs and then visit them.
        etf_data_list = []
        for link in links:
             try:
                full_name = link.text_content().strip()
                href = link.get_attribute("href")
                
                # Get AUM from list page
                # The structure is often: 
                # <div>
                #   ...
                #   <a ...>Name</a>
                #   ...
                #   <div>...純資産... 123 億円 ...</div>
                # </div>
                # We need to find the container that includes both the link and the AUM.
                # Based on inspection, we might need to go up a few levels.
                
                # Get AUM from list page
                # The "純資産" label is likely in the header, not the row.
                # We should find the row and extract the last number (AUM).
                
                # Try to find the row (tr)
                row = link.locator("xpath=./ancestor::tr")
                if row.count() == 0:
                    # Fallback to grandparent if not a table row (e.g. div structure)
                    row = link.locator("xpath=../..")
                
                text = row.text_content()
                
                aum_text = "N/A"
                # Extract all numbers (including decimals)
                # We want to ignore numbers in the name if possible, but usually AUM is at the end.
                # Regex to find numbers like 1,234.56 or 123
                numbers = re.findall(r'[-+]?[\d,]+\.?\d*', text)
                
                if numbers:
                    # The last number is likely the AUM (or the one before it if there's something else)
                    # Based on inspection: Price, Change, AUM.
                    # AUM is 253.95.
                    # Price is 5,106,584.
                    # Change is +24,304.
                    # So AUM is likely the last one.
                    aum_text = numbers[-1]
                    # Remove commas
                    aum_text = aum_text.replace(",", "")
                
                etf_data_list.append({
                    "name": full_name,
                    "url": href,
                    "aum": aum_text
                })
             except Exception as e:
                 print(f"Error extracting list data: {e}")

        # Now visit detail pages
        for item in etf_data_list:
            try:
                if item["url"]:
                    detail_url = self.url.rstrip("/etf/") + item["url"] # Construct absolute URL if relative
                    if item["url"].startswith("/"):
                         detail_url = "https://www.rakuten-toushin.co.jp" + item["url"]
                    elif item["url"].startswith("http"):
                        detail_url = item["url"]
                    
                    self.page.goto(detail_url)
                    # Wait for content
                    self.page.wait_for_load_state("domcontentloaded")
                    
                    # Extract Ticker
                    # Look for "証券コード：XXXX" or similar
                    content = self.page.content()
                    match = re.search(r'証券コード[：:]\s*(\d{4})', content)
                    if match:
                        item["ticker"] = match.group(1)
                    else:
                        # Try finding it in a table
                        # Sometimes it's in a th/td pair
                        ticker_match = self.page.get_by_text("証券コード", exact=False)
                        if ticker_match.count() > 0:
                             # Look at sibling or parent's text
                             parent_text = ticker_match.first.locator("xpath=..").text_content()
                             code_match = re.search(r'(\d{4})', parent_text)
                             if code_match:
                                 item["ticker"] = code_match.group(1)
                             else:
                                 item["ticker"] = None
                        else:
                            item["ticker"] = None
                else:
                    item["ticker"] = None

                etfs.append({
                    "ticker": item["ticker"],
                    "name": item["name"],
                    "aum": item["aum"] + " 億円", 
                    "currency": "JPY"
                })
            except Exception as e:
                print(f"Error extracting detail data for {item['name']}: {e}")
                continue

        return etfs
