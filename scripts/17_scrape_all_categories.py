#!/usr/bin/env python3
"""
Scrape 20 products from multiple J.Crew categories
"""

import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import requests
import re
from tqdm import tqdm


# Define categories to scrape
CATEGORIES = {
    # Men's
    "mens-shirts-casual": "https://www.jcrew.com/mx/plp/mens/categories/clothing/shirts",
    "mens-shirts-dress": "https://www.jcrew.com/mx/plp/mens/categories/clothing/shirts/dress-shirts",
    "mens-pants-chinos": "https://www.jcrew.com/mx/plp/mens/categories/clothing/pants/chinos",
    "mens-pants-dress": "https://www.jcrew.com/mx/plp/mens/categories/clothing/pants/dress",
    "mens-sweaters": "https://www.jcrew.com/mx/plp/mens/categories/clothing/sweaters",
    "mens-jeans": "https://www.jcrew.com/mx/plp/mens/categories/clothing/jeans",

    # Women's
    "womens-shirts": "https://www.jcrew.com/mx/plp/womens/categories/clothing/shirts-and-tops",
    "womens-sweaters": "https://www.jcrew.com/mx/plp/womens/categories/clothing/sweaters",
    "womens-pants": "https://www.jcrew.com/mx/plp/womens/categories/clothing/pants",
    "womens-jeans": "https://www.jcrew.com/mx/plp/womens/categories/clothing/jeans",
    "womens-dresses": "https://www.jcrew.com/mx/plp/womens/categories/clothing/dresses-and-jumpsuits",
    "womens-skirts": "https://www.jcrew.com/mx/plp/womens/categories/clothing/skirts",
}


class MultiCategoryScraper:
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.output_dir = self.project_root / "original_products"
        self.output_dir.mkdir(exist_ok=True)

        # Setup Chrome
        chrome_options = Options()
        chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')

        self.driver = webdriver.Chrome(options=chrome_options)

    def extract_product_urls_from_page(self, url):
        """Extract product URLs from a category page"""
        self.driver.get(url)
        time.sleep(3)  # Wait for page load

        html = self.driver.page_source
        pattern = r'href="(/mx/[pm]/[^"]+)"'
        matches = re.findall(pattern, html)

        product_urls = set()
        for url in matches:
            url = url.split('?')[0].split('#')[0]
            if '/p/' in url or '/m/' in url:
                product_urls.add(url)

        return list(product_urls)

    def scrape_product(self, product_url, product_id):
        """Scrape a single product"""
        full_url = f"https://www.jcrew.com{product_url}"

        # Skip if already scraped
        product_dir = self.output_dir / product_id
        if (product_dir / "index.html").exists():
            return True

        try:
            self.driver.get(full_url)
            time.sleep(2)

            # Scroll
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
            time.sleep(1)
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

            html = self.driver.page_source

            # Save HTML
            product_dir.mkdir(exist_ok=True)
            with open(product_dir / "index.html", 'w', encoding='utf-8') as f:
                f.write(html)

            # Extract and download images
            soup = BeautifulSoup(html, 'html.parser')
            image_urls = set()

            for img in soup.find_all('img'):
                for attr in ['src', 'data-src']:
                    url = img.get(attr, '')
                    if url and 's7-img-facade' in url:
                        if url.startswith('//'):
                            url = 'https:' + url
                        elif url.startswith('/'):
                            url = 'https://www.jcrew.com' + url
                        url = url.split('?')[0]
                        image_urls.add(url)

                if img.get('srcset'):
                    for item in img['srcset'].split(','):
                        parts = item.strip().split()
                        if parts and 's7-img-facade' in parts[0]:
                            url = parts[0]
                            if url.startswith('//'):
                                url = 'https:' + url
                            elif url.startswith('/'):
                                url = 'https://www.jcrew.com' + url
                            url = url.split('?')[0]
                            image_urls.add(url)

            # Download images
            images_dir = product_dir / "images"
            images_dir.mkdir(exist_ok=True)

            for i, url in enumerate(image_urls):
                try:
                    filename = f"{i:02d}_{Path(url).name}"
                    if not any(filename.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png']):
                        filename += '.jpg'

                    response = requests.get(url, timeout=10)
                    if response.status_code == 200 and len(response.content) > 0:
                        with open(images_dir / filename, 'wb') as f:
                            f.write(response.content)
                except:
                    pass

            return True
        except Exception as e:
            print(f"  Error: {e}")
            return False

    def scrape_category(self, category_name, category_url, limit=20):
        """Scrape products from a category"""
        print(f"\n{'='*60}")
        print(f"Category: {category_name}")
        print(f"{'='*60}")

        # Get product URLs
        product_urls = self.extract_product_urls_from_page(category_url)
        print(f"Found {len(product_urls)} products")

        # Limit to requested number
        product_urls = product_urls[:limit]
        print(f"Scraping {len(product_urls)} products...\n")

        success = 0
        for url in tqdm(product_urls, desc=f"{category_name}"):
            product_id = url.split('/')[-1]
            if self.scrape_product(url, product_id):
                success += 1

        print(f"✓ Scraped {success}/{len(product_urls)} products")

    def scrape_all(self, limit_per_category=20):
        """Scrape all categories"""
        print(f"\n{'='*60}")
        print(f"Scraping {len(CATEGORIES)} Categories")
        print(f"{'='*60}\n")

        for category_name, category_url in CATEGORIES.items():
            try:
                self.scrape_category(category_name, category_url, limit_per_category)
            except Exception as e:
                print(f"Error with {category_name}: {e}")

        print(f"\n{'='*60}")
        print("✓ All categories scraped!")
        print(f"{'='*60}\n")

    def close(self):
        self.driver.quit()


if __name__ == "__main__":
    scraper = MultiCategoryScraper()
    try:
        scraper.scrape_all(limit_per_category=20)
    finally:
        scraper.close()
