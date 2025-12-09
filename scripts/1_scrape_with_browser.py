#!/usr/bin/env python3
"""
Scrape jcrew.com using Selenium to capture fully-rendered page.
This will get all the dynamic content loaded by JavaScript.
"""

import os
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import requests
from tqdm import tqdm


class BrowserScraper:
    def __init__(self, output_dir="original_full"):
        self.project_root = Path(__file__).parent.parent
        self.output_dir = self.project_root / output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Setup Chrome options
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')

        # Initialize the driver
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.implicitly_wait(10)

    def scrape_page(self, url):
        """Scrape a page and wait for content to load."""
        print(f"\n{'='*60}")
        print(f"Loading {url}")
        print(f"{'='*60}\n")

        self.driver.get(url)

        # Wait for Builder.io content to load
        print("Waiting for dynamic content to load...")
        time.sleep(5)  # Initial wait

        # Scroll to load lazy content
        print("Scrolling to load lazy content...")
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
        time.sleep(2)
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)
        self.driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(2)

        # Get the fully rendered HTML
        html = self.driver.page_source

        # Save HTML
        html_path = self.output_dir / "index.html"
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"✓ Saved HTML: {html_path}")

        # Parse and download images
        soup = BeautifulSoup(html, 'html.parser')
        self.download_images(soup)
        self.download_css(soup)

        return html

    def download_images(self, soup):
        """Download all images from the page."""
        print(f"\n{'='*60}")
        print("Downloading images...")
        print(f"{'='*60}\n")

        image_urls = set()

        # Get images from img tags
        for img in soup.find_all('img'):
            src = img.get('src') or img.get('data-src')
            if src and not src.startswith('data:'):
                if src.startswith('//'):
                    src = 'https:' + src
                elif src.startswith('/'):
                    src = 'https://www.jcrew.com' + src
                if src.startswith('http'):
                    image_urls.add(src)

        # Get images from video posters
        for video in soup.find_all('video'):
            poster = video.get('poster')
            if poster and not poster.startswith('data:'):
                if poster.startswith('//'):
                    poster = 'https:' + poster
                elif poster.startswith('/'):
                    poster = 'https://www.jcrew.com' + poster
                if poster.startswith('http'):
                    image_urls.add(poster)

        print(f"Found {len(image_urls)} images to download\n")

        for url in tqdm(list(image_urls), desc="Downloading images"):
            self.download_file(url)

    def download_css(self, soup):
        """Download CSS files."""
        print(f"\n{'='*60}")
        print("Downloading CSS files...")
        print(f"{'='*60}\n")

        css_urls = set()

        for link in soup.find_all('link', rel='stylesheet'):
            href = link.get('href')
            if href:
                if href.startswith('//'):
                    href = 'https:' + href
                elif href.startswith('/'):
                    href = 'https://www.jcrew.com' + href
                if href.startswith('http'):
                    css_urls.add(href)

        print(f"Found {len(css_urls)} CSS files to download\n")

        for url in tqdm(list(css_urls), desc="Downloading CSS"):
            self.download_file(url)

    def download_file(self, url):
        """Download a file and save it locally."""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)

            # Create path
            path = parsed.netloc + parsed.path
            if path.endswith('/'):
                path += 'index.html'

            local_path = self.output_dir / path

            # Skip if exists
            if local_path.exists():
                return

            # Download
            response = requests.get(url, timeout=10)
            response.raise_for_status()

            # Save
            local_path.parent.mkdir(parents=True, exist_ok=True)
            with open(local_path, 'wb') as f:
                f.write(response.content)

        except Exception as e:
            pass  # Silently skip errors

    def close(self):
        """Close the browser."""
        self.driver.quit()


def main():
    scraper = BrowserScraper()

    try:
        scraper.scrape_page("https://www.jcrew.com")

        print(f"\n{'='*60}")
        print("✓ Scraping complete!")
        print(f"✓ Files saved to: {scraper.output_dir}")
        print(f"{'='*60}\n")
        print("Next steps:")
        print("1. Run: python scripts/1.5_detect_people.py")
        print("2. Run: python scripts/2_monkeyfy.py")
        print("3. Rebuild the site")

    finally:
        scraper.close()


if __name__ == "__main__":
    main()
