from abc import ABC, abstractmethod
from typing import List, Dict, Any
from playwright.sync_api import Page

class BaseScraper(ABC):
    def __init__(self, page: Page):
        self.page = page

    @abstractmethod
    def extract(self) -> List[Dict[str, Any]]:
        """
        Extracts ETF data from the website.
        Returns a list of dictionaries, where each dictionary represents an ETF
        and contains keys: 'code', 'name', 'aum', 'currency', 'aum_unit'.
        """
        pass
