import argparse
import json
from playwright.sync_api import sync_playwright
from scrapers.globalx import GlobalXScraper
from scrapers.maxis import MAXISScraper
from scrapers.nextfunds import NextFundsScraper
from scrapers.daiwa import DaiwaScraper
from scrapers.smds import SMDSScraper
from scrapers.smtrust import SMTrustScraper
from scrapers.amone import AMOneScraper
from scrapers.blackrock import BlackRockScraper
from scrapers.rakuten import RakutenScraper
from scrapers.ja_asset import JAAssetScraper

def main():
    parser = argparse.ArgumentParser(description="ETF Metadata Scraper")
    parser.add_argument("--site", type=str, help="Specific site to scrape (e.g., globalx)")
    parser.add_argument("--all", action="store_true", help="Scrape all sites")
    parser.add_argument("--output", type=str, default="etf_data.json", help="Output JSON file")
    args = parser.parse_args()

    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        if args.site == "globalx" or args.all:
            print("Scraping Global X...")
            page = browser.new_page()
            scraper = GlobalXScraper(page)
            results.extend(scraper.extract())
            page.close()

        if args.site == "maxis" or args.all:
            print("Scraping MAXIS...")
            page = browser.new_page()
            scraper = MAXISScraper(page)
            results.extend(scraper.extract())
            page.close()

        if args.site == "nextfunds" or args.all:
            print("Scraping NEXT FUNDS...")
            page = browser.new_page()
            scraper = NextFundsScraper(page)
            results.extend(scraper.extract())
            page.close()

        if args.site == "daiwa" or args.all:
            print("Scraping Daiwa...")
            page = browser.new_page()
            scraper = DaiwaScraper(page)
            results.extend(scraper.extract())
            page.close()

        if args.site == "smds" or args.all:
            print("Scraping SMDS...")
            page = browser.new_page()
            scraper = SMDSScraper(page)
            results.extend(scraper.extract())
            page.close()

        if args.site == "smtrust" or args.all:
            print("Scraping SM Trust...")
            page = browser.new_page()
            scraper = SMTrustScraper(page)
            results.extend(scraper.extract())
            page.close()

        if args.site == "amone" or args.all:
            print("Scraping AM One...")
            page = browser.new_page()
            scraper = AMOneScraper(page)
            results.extend(scraper.extract())
            page.close()

        if args.site == "blackrock" or args.all:
            print("Scraping BlackRock...")
            page = browser.new_page()
            scraper = BlackRockScraper(page)
            results.extend(scraper.extract())
            page.close()

        if args.site == "rakuten" or args.all:
            print("Scraping Rakuten...")
            page = browser.new_page()
            scraper = RakutenScraper(page)
            results.extend(scraper.extract())
            page.close()

        if args.site == "ja_asset" or args.all:
            print("Scraping JA Asset...")
            page = browser.new_page()
            scraper = JAAssetScraper(page)
            results.extend(scraper.extract())
            page.close()

        browser.close()

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"Scraping complete. Data saved to {args.output}")

if __name__ == "__main__":
    main()
