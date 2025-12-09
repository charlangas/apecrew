#!/usr/bin/env python3
"""
Scrape J.Crew category pages (e.g., /plp/womens/categories/clothing/sweaters)
"""

import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from urllib.parse import urljoin, urlparse, parse_qs
import requests
from bs4 import BeautifulSoup
from tqdm import tqdm


class CategoryScraper:
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.output_dir = self.project_root / "original_categories"
        self.output_dir.mkdir(exist_ok=True)

        # Setup headless Chrome
        chrome_options = Options()
        chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

    def scrape_category(self, category_url, category_name):
        """Scrape a single category page"""
        print(f"\n{'='*60}")
        print(f"Scraping: {category_name}")
        print(f"URL: {category_url}")
        print(f"{'='*60}\n")

        # Create directory for this category
        category_dir = self.output_dir / category_name
        category_dir.mkdir(exist_ok=True)

        # Load page
        self.driver.get(category_url)
        print("Page loaded, waiting for content...")

        # Wait for products to load
        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "product-tile__image"))
            )
            print("Products found!")
        except:
            print("Warning: Could not find product tiles")

        # Scroll to load lazy images
        print("Scrolling to load images...")
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
        time.sleep(2)
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)

        # Get fully rendered HTML
        html = self.driver.page_source

        # Save HTML
        html_file = category_dir / "index.html"
        print(f"Saving HTML to {html_file}...")
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html)

        # Parse HTML and find images
        soup = BeautifulSoup(html, 'html.parser')

        # Find all product images
        image_urls = set()

        # Look for img tags with product images
        for img in soup.find_all('img'):
            src = img.get('src', '')
            data_src = img.get('data-src', '')

            for url in [src, data_src]:
                if url and any(ext in url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    # Convert relative URLs to absolute
                    if url.startswith('//'):
                        url = 'https:' + url
                    elif url.startswith('/'):
                        url = 'https://www.jcrew.com' + url

                    # Filter out icons and very small images
                    if not any(skip in url.lower() for skip in ['icon', 'logo', 'sprite', 'badge']):
                        image_urls.add(url)

        # Also check srcset
        for img in soup.find_all('img', srcset=True):
            srcset = img['srcset']
            if srcset:
                for item in srcset.split(','):
                    parts = item.strip().split()
                    if parts:
                        url = parts[0]
                        if any(ext in url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                            if url.startswith('//'):
                                url = 'https:' + url
                            elif url.startswith('/'):
                                url = 'https://www.jcrew.com' + url
                            image_urls.add(url)

        print(f"\nFound {len(image_urls)} unique image URLs")

        # Download images
        images_dir = category_dir / "images"
        images_dir.mkdir(exist_ok=True)

        successful_downloads = 0
        for url in tqdm(image_urls, desc="Downloading images"):
            try:
                # Generate filename from URL
                parsed = urlparse(url)
                path_parts = parsed.path.split('/')
                filename = path_parts[-1]

                # Remove query params for filename
                if '?' in filename:
                    filename = filename.split('?')[0]

                # Ensure we have an extension
                if not any(filename.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    filename += '.jpg'

                output_path = images_dir / filename

                # Download
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    with open(output_path, 'wb') as f:
                        f.write(response.content)
                    successful_downloads += 1
            except Exception as e:
                print(f"Error downloading {url}: {e}")

        print(f"\n✓ Successfully downloaded {successful_downloads} images")
        print(f"✓ Saved to: {category_dir}")

    def scrape_multiple_categories(self):
        """Scrape multiple category pages"""
        categories = [
            ("https://www.jcrew.com/mx/plp/womens/categories/clothing/sweaters", "womens-sweaters"),
            ("https://www.jcrew.com/mx/plp/womens/categories/clothing/jeans", "womens-jeans"),
            ("https://www.jcrew.com/mx/plp/mens/categories/clothing/shirts", "mens-shirts"),
        ]

        for url, name in categories:
            try:
                self.scrape_category(url, name)
            except Exception as e:
                print(f"Error scraping {name}: {e}")

        print(f"\n{'='*60}")
        print("✓ Category scraping complete!")
        print(f"✓ Output directory: {self.output_dir}")
        print(f"{'='*60}\n")

    def close(self):
        self.driver.quit()


if __name__ == "__main__":
    scraper = CategoryScraper()
    try:
        scraper.scrape_multiple_categories()
    finally:
        scraper.close()
