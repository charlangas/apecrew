#!/usr/bin/env python3
"""
Scrape jcrew.com homepage, CSS files, and images.
Preserves directory structure in the 'original' folder.
"""

import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from pathlib import Path
import time


class JCrewScraper:
    def __init__(self, base_url="https://www.jcrew.com", output_dir="../original"):
        self.base_url = base_url
        self.output_dir = Path(__file__).parent / output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
        self.downloaded = set()

    def get_local_path(self, url):
        """Convert URL to local file path, preserving directory structure."""
        parsed = urlparse(url)

        # Remove leading slash and use domain + path
        path = parsed.netloc + parsed.path

        # If path ends with '/', add 'index.html'
        if path.endswith('/'):
            path += 'index.html'

        # If no extension, assume it's a directory and add index.html
        if '.' not in Path(path).name:
            path += '/index.html'

        return self.output_dir / path

    def download_file(self, url, local_path=None):
        """Download a file and save it locally."""
        if url in self.downloaded:
            return

        # Skip data URLs and empty URLs
        if not url or url.startswith('data:') or url.startswith('javascript:'):
            return

        try:
            # Make URL absolute
            absolute_url = urljoin(self.base_url, url)

            if local_path is None:
                local_path = self.get_local_path(absolute_url)

            # Skip if already exists
            if local_path.exists():
                print(f"✓ Already exists: {local_path}")
                self.downloaded.add(url)
                return

            print(f"Downloading: {absolute_url}")
            response = self.session.get(absolute_url, timeout=30)
            response.raise_for_status()

            # Create directory if it doesn't exist
            local_path.parent.mkdir(parents=True, exist_ok=True)

            # Write file
            with open(local_path, 'wb') as f:
                f.write(response.content)

            print(f"✓ Saved: {local_path}")
            self.downloaded.add(url)

            # Be polite - small delay between requests
            time.sleep(0.5)

        except Exception as e:
            print(f"✗ Error downloading {url}: {e}")

    def scrape_homepage(self):
        """Scrape the homepage and download all resources."""
        print(f"\n{'='*60}")
        print(f"Scraping J.Crew homepage: {self.base_url}")
        print(f"{'='*60}\n")

        # Download homepage HTML
        try:
            response = self.session.get(self.base_url, timeout=30)
            response.raise_for_status()
            html_content = response.text

            # Save homepage HTML
            homepage_path = self.output_dir / "www.jcrew.com" / "index.html"
            homepage_path.parent.mkdir(parents=True, exist_ok=True)
            with open(homepage_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            print(f"✓ Saved homepage: {homepage_path}\n")

        except Exception as e:
            print(f"✗ Error fetching homepage: {e}")
            return

        # Parse HTML
        soup = BeautifulSoup(html_content, 'html.parser')

        # Download CSS files
        print(f"\n{'='*60}")
        print("Downloading CSS files...")
        print(f"{'='*60}\n")

        css_links = soup.find_all('link', rel='stylesheet')
        print(f"Found {len(css_links)} CSS files\n")

        for link in css_links:
            href = link.get('href')
            if href:
                self.download_file(href)

        # Download images
        print(f"\n{'='*60}")
        print("Downloading images...")
        print(f"{'='*60}\n")

        images = soup.find_all('img')
        print(f"Found {len(images)} images\n")

        for img in images:
            src = img.get('src') or img.get('data-src')
            if src:
                self.download_file(src)

        # Also download images from srcset attributes
        for img in soup.find_all('img', srcset=True):
            srcset = img.get('srcset', '')
            # srcset format: "url1 1x, url2 2x" or "url1 100w, url2 200w"
            for item in srcset.split(','):
                parts = item.strip().split()
                if parts:
                    url = parts[0]
                    if url:
                        self.download_file(url)

        # Download background images from style attributes
        elements_with_style = soup.find_all(style=True)
        print(f"\nFound {len(elements_with_style)} elements with inline styles")

        for element in elements_with_style:
            style = element.get('style', '')
            if 'url(' in style:
                # Extract URLs from style="background-image: url(...)"
                import re
                urls = re.findall(r'url\([\'"]?([^\'"()]+)[\'"]?\)', style)
                for url in urls:
                    self.download_file(url)

        # Download product images from entire HTML (including script tags, video posters, etc.)
        print(f"\n{'='*60}")
        print("Extracting product images from entire HTML...")
        print(f"{'='*60}\n")

        import re
        # Find all JPG, JPEG, PNG, WebP, and GIF URLs in the HTML
        image_patterns = [
            r'https?://[^\s"\'>]+\.jpg[^\s"\'>]*',
            r'https?://[^\s"\'>]+\.jpeg[^\s"\'>]*',
            r'https?://[^\s"\'>]+\.png[^\s"\'>]*',
            r'https?://[^\s"\'>]+\.webp[^\s"\'>]*',
            r'https?://[^\s"\'>]+\.gif[^\s"\'>]*',
        ]

        product_images = set()
        for pattern in image_patterns:
            matches = re.findall(pattern, html_content, re.IGNORECASE)
            product_images.update(matches)

        print(f"Found {len(product_images)} product image URLs\n")

        for img_url in product_images:
            # Clean up URL (remove trailing characters)
            img_url = img_url.rstrip('\\').rstrip('"').rstrip("'")
            self.download_file(img_url)

        # Download video poster images
        videos = soup.find_all('video')
        print(f"\nFound {len(videos)} video elements")
        for video in videos:
            poster = video.get('poster')
            if poster:
                self.download_file(poster)

        print(f"\n{'='*60}")
        print(f"✓ Scraping complete!")
        print(f"✓ Total files downloaded: {len(self.downloaded)}")
        print(f"✓ Output directory: {self.output_dir.absolute()}")
        print(f"{'='*60}\n")


def main():
    scraper = JCrewScraper()
    scraper.scrape_homepage()


if __name__ == "__main__":
    main()
