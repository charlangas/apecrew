#!/usr/bin/env python3
"""
Scrape J.Crew product detail pages
"""

import re
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import requests
from tqdm import tqdm


class ProductScraper:
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.output_dir = self.project_root / "original_products"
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

    def extract_product_urls_from_category(self, category_dir):
        """Extract product URLs from a category page"""
        html_file = category_dir / "index.html"
        if not html_file.exists():
            return []

        with open(html_file, 'r', encoding='utf-8') as f:
            html = f.read()

        # Find product URLs
        product_urls = set()
        pattern = r'href="(/mx/[pm]/[^"]+)"'
        matches = re.findall(pattern, html)

        for url in matches:
            # Clean up URL (remove query params and anchors)
            url = url.split('?')[0].split('#')[0]
            # Only keep product detail pages (have /p/ or /m/)
            if '/p/' in url or '/m/' in url:
                product_urls.add(url)

        return list(product_urls)

    def get_all_product_urls(self):
        """Get product URLs from all category pages"""
        categories_dir = self.project_root / "original_categories"
        all_urls = set()

        if not categories_dir.exists():
            return []

        for category_dir in categories_dir.iterdir():
            if category_dir.is_dir():
                urls = self.extract_product_urls_from_category(category_dir)
                all_urls.update(urls)
                print(f"Found {len(urls)} products in {category_dir.name}")

        return list(all_urls)

    def scrape_product(self, product_url, product_id):
        """Scrape a single product page"""
        full_url = f"https://www.jcrew.com{product_url}"

        print(f"\n{'='*60}")
        print(f"Scraping: {product_id}")
        print(f"URL: {full_url}")
        print(f"{'='*60}\n")

        # Create directory for this product
        product_dir = self.output_dir / product_id
        product_dir.mkdir(exist_ok=True)

        # Load page
        self.driver.get(full_url)
        print("Page loaded, waiting for images...")

        # Wait for product images to load
        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "product-tile__image"))
            )
        except:
            try:
                WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.TAG_NAME, "img"))
                )
            except:
                print("Warning: Could not find images")

        # Scroll to load lazy images
        print("Scrolling to load images...")
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
        time.sleep(2)
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)

        # Get HTML
        html = self.driver.page_source

        # Save HTML
        html_file = product_dir / "index.html"
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html)

        # Parse and find images
        soup = BeautifulSoup(html, 'html.parser')

        image_urls = set()

        # Look for all img tags
        for img in soup.find_all('img'):
            # For product pages, specifically look for s7-img-facade images
            for attr in ['src', 'data-src']:
                url = img.get(attr, '')
                if url:
                    # Include s7-img-facade for product pages
                    if 's7-img-facade' in url:
                        if url.startswith('//'):
                            url = 'https:' + url
                        elif url.startswith('/'):
                            url = 'https://www.jcrew.com' + url
                        # Get highest quality version
                        url = url.split('?')[0]  # Remove query params
                        image_urls.add(url)
                    elif any(ext in url.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                        if url.startswith('//'):
                            url = 'https:' + url
                        elif url.startswith('/'):
                            url = 'https://www.jcrew.com' + url
                        # Filter out tracking pixels and icons
                        if not any(skip in url.lower() for skip in ['icon', 'logo', 'sprite', 'badge', 'pixel', 'execute-api', 'teads']):
                            image_urls.add(url)

            # Check srcset
            if img.get('srcset'):
                for item in img['srcset'].split(','):
                    parts = item.strip().split()
                    if parts:
                        url = parts[0]
                        if 's7-img-facade' in url:
                            if url.startswith('//'):
                                url = 'https:' + url
                            elif url.startswith('/'):
                                url = 'https://www.jcrew.com' + url
                            # Get base URL without params for highest quality
                            url = url.split('?')[0]
                            image_urls.add(url)

        print(f"Found {len(image_urls)} image URLs")

        # Download images
        images_dir = product_dir / "images"
        images_dir.mkdir(exist_ok=True)

        successful = 0
        for i, url in enumerate(tqdm(image_urls, desc="Downloading")):
            try:
                # Generate filename
                if '?' in url:
                    base = url.split('?')[0]
                else:
                    base = url

                filename = Path(base).name
                if not any(filename.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    filename += '.jpg'

                # Add index to avoid collisions
                filename = f"{i:02d}_{filename}"
                output_path = images_dir / filename

                # Download
                response = requests.get(url, timeout=10)
                if response.status_code == 200 and len(response.content) > 0:
                    with open(output_path, 'wb') as f:
                        f.write(response.content)
                    successful += 1
            except Exception as e:
                print(f"Error downloading {url}: {e}")

        print(f"✓ Downloaded {successful} images")
        print(f"✓ Saved to: {product_dir}")

    def scrape_products(self, limit=5):
        """Scrape multiple product pages"""
        print("\n" + "="*60)
        print("Extracting Product URLs from Categories")
        print("="*60 + "\n")

        product_urls = self.get_all_product_urls()
        print(f"\nFound {len(product_urls)} unique products")

        # Limit for testing
        product_urls = product_urls[:limit]
        print(f"Scraping first {len(product_urls)} products...\n")

        for url in product_urls:
            # Extract product ID from URL
            product_id = url.split('/')[-1].split('?')[0]

            try:
                self.scrape_product(url, product_id)
            except Exception as e:
                print(f"Error scraping {product_id}: {e}")

        print(f"\n{'='*60}")
        print("✓ Product scraping complete!")
        print(f"✓ Output directory: {self.output_dir}")
        print(f"{'='*60}\n")

    def close(self):
        self.driver.quit()


if __name__ == "__main__":
    scraper = ProductScraper()
    try:
        scraper.scrape_products(limit=5)  # Start with 5 products
    finally:
        scraper.close()
