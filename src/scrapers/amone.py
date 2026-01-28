from typing import List, Dict, Any
from .base import BaseScraper
from utils.currency import CurrencyConverter
import re
import time

class AMOneScraper(BaseScraper):
    def extract(self) -> List[Dict[str, Any]]:
        # Step 1: Go to the fund top page and navigate to price list
        self.page.goto("https://www.am-one.co.jp/fund/")
        
        # Click "基準価額一覧" (Price List)
        try:
            self.page.click("text=基準価額一覧")
            self.page.wait_for_load_state("networkidle")
        except:
            # Fallback to direct URL if click fails
            self.page.goto("https://www.am-one.co.jp/fund/fundlist/")

        # Click "ETF" tab/filter
        try:
            # The subagent found it's an li with text ETF, likely clickable
            self.page.click("//li[contains(text(), 'ETF')]")
            self.page.wait_for_timeout(3000) # Wait for filter to apply
        except Exception as e:
            print(f"Could not click ETF filter: {e}")

        # Step 2: Get detail links
        # Look for links that go to /fund/ and have "ファンド詳細" (Fund Detail)
        # The subagent clicked an image with alt="ファンド詳細" inside an anchor
        
        self.page.wait_for_selector("a[href*='/fund/']")
        
        fund_links = self.page.evaluate("""() => {
            const links = [];
            const anchors = document.querySelectorAll("a[href*='/fund/']");
            anchors.forEach(a => {
                // Check if it's a detail link (usually contains numeric ID)
                // e.g. /fund/123456/
                if (/\\/fund\\/\\d+\\/$/.test(a.href)) {
                     if (!links.includes(a.href)) {
                        links.push(a.href);
                     }
                }
            });
            return links;
        }""")
        
        # Filter out duplicates and non-detail links if any
        fund_links = sorted(list(set(fund_links)))
        
        results = []
        converter = CurrencyConverter()

        # Step 3: Visit each detail page
        for link in fund_links:
            try:
                self.page.goto(link)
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
                    // "純資産総額 88.39 億円"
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
