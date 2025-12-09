#!/usr/bin/env python3
"""
Rebuild category pages with monkeyfied images
"""

import re
import shutil
from pathlib import Path
from bs4 import BeautifulSoup


class CategoryPageRebuilder:
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.original_dir = self.project_root / "original_categories"
        self.processed_dir = self.project_root / "processed_categories"
        self.site_dir = self.project_root / "site"

    def fix_image_path(self, url, category_name, available_images):
        """Fix image URL to point to local monkeyfied version"""
        if not url or url.startswith(('data:', 'javascript:', 'mailto:', '#')):
            return url

        # Skip product image service URLs - keep them external
        if 's7-img-facade' in url or 's7d' in url:
            # Keep these as J.Crew CDN URLs
            if not url.startswith(('http://', 'https://', '//')):
                if url.startswith('/'):
                    return 'https://www.jcrew.com' + url
                else:
                    return 'https://www.jcrew.com/' + url
            return url

        # Convert absolute URLs to relative
        original_url = url
        url = re.sub(r'^https?://[^/]+/', '', url)
        url = re.sub(r'^//[^/]+/', '', url)

        # Remove leading slash
        if url.startswith('/'):
            url = url[1:]

        # Skip other external URLs
        if url.startswith(('http://', 'https://', '//')):
            return url

        # Extract filename
        filename = Path(url).name
        if '?' in filename:
            filename = filename.split('?')[0]

        # Only replace if we have this image locally
        if filename in available_images:
            return f"categories/{category_name}/{filename}"

        # Otherwise keep original URL
        return original_url

    def remove_modals(self, soup):
        """Remove modal elements from HTML"""
        removed_count = 0

        # Remove WelcomeMat modal
        for div in soup.find_all('div'):
            if div.get('class'):
                classes = ' '.join(div.get('class'))
                if 'WelcomeMatContainer__welcomemat' in classes:
                    div.decompose()
                    removed_count += 1
                    break

        # Remove global overlay
        for div in soup.find_all('div'):
            if div.get('class'):
                classes = ' '.join(div.get('class'))
                if 'GlobalContainer__overlay' in classes:
                    div.decompose()
                    removed_count += 1
                    break

        # Remove Clarip DNS manager
        for div in soup.find_all('div'):
            if div.get('class'):
                classes = ' '.join(div.get('class'))
                if 'clarip-dns-manager' in classes:
                    div.decompose()
                    removed_count += 1
                    break

        return removed_count

    def rebuild_category(self, category_dir):
        """Rebuild a single category page"""
        category_name = category_dir.name
        html_file = category_dir / "index.html"

        if not html_file.exists():
            print(f"No HTML found for {category_name}")
            return

        print(f"\n{'='*60}")
        print(f"Rebuilding: {category_name}")
        print(f"{'='*60}\n")

        # Get list of available local images
        processed_category = self.processed_dir / category_name
        available_images = set()
        if processed_category.exists():
            available_images = {f.name for f in processed_category.iterdir() if f.is_file()}
        print(f"Found {len(available_images)} local images")

        # Read HTML
        with open(html_file, 'r', encoding='utf-8') as f:
            html = f.read()

        soup = BeautifulSoup(html, 'html.parser')

        # Remove modals
        removed_modals = self.remove_modals(soup)
        print(f"Removed {removed_modals} modals")

        # Fix image paths
        img_count = 0
        for img in soup.find_all('img'):
            for attr in ['src', 'data-src']:
                if img.get(attr):
                    old_src = img[attr]
                    new_src = self.fix_image_path(old_src, category_name, available_images)
                    if new_src != old_src:
                        img[attr] = new_src
                        img_count += 1

            # Fix srcset
            if img.get('srcset'):
                srcset = img['srcset']
                if srcset and srcset.strip():
                    parts = []
                    for item in srcset.split(','):
                        item = item.strip()
                        if item:
                            words = item.split()
                            if words:
                                url = self.fix_image_path(words[0], category_name, available_images)
                                descriptor = ' '.join(words[1:]) if len(words) > 1 else ''
                                parts.append(f"{url} {descriptor}".strip())
                    img['srcset'] = ', '.join(parts) if parts else ''

        print(f"Fixed {img_count} image references")

        # Add modal-blocking CSS
        hide_modals_style = soup.new_tag('style')
        hide_modals_style.string = '''
            /* Hide all modals and overlays */
            [class*="WelcomeMatContainer"],
            [class*="GlobalContainer__overlay"],
            .clarip-dns-manager,
            [class*="modal"],
            [class*="Modal"],
            [class*="popup"],
            [class*="overlay"],
            [role="dialog"],
            [aria-modal="true"] {
                display: none !important;
                visibility: hidden !important;
            }

            /* Ensure body can scroll */
            body {
                overflow: auto !important;
                position: static !important;
            }
        '''
        if soup.head:
            soup.head.append(hide_modals_style)

        # Create output directory in site
        category_site_dir = self.site_dir / "categories" / category_name
        category_site_dir.mkdir(parents=True, exist_ok=True)

        # Copy processed images
        processed_category = self.processed_dir / category_name
        if processed_category.exists():
            for img_file in processed_category.iterdir():
                if img_file.is_file():
                    shutil.copy2(img_file, category_site_dir / img_file.name)

        # Write HTML
        output_html = category_site_dir / "index.html"
        with open(output_html, 'w', encoding='utf-8') as f:
            f.write(str(soup))

        print(f"✓ Saved to: {output_html}")

    def rebuild_all_categories(self):
        """Rebuild all category pages"""
        if not self.original_dir.exists():
            print(f"Original categories directory not found: {self.original_dir}")
            return

        category_dirs = [d for d in self.original_dir.iterdir() if d.is_dir()]

        print(f"\nFound {len(category_dirs)} categories to rebuild")

        for category_dir in category_dirs:
            self.rebuild_category(category_dir)

        print(f"\n{'='*60}")
        print("✓ All category pages rebuilt!")
        print(f"✓ Location: {self.site_dir / 'categories'}")
        print(f"{'='*60}\n")
        print("Test them:")
        for category_dir in category_dirs:
            print(f"  http://localhost:8000/categories/{category_dir.name}/")


if __name__ == "__main__":
    rebuilder = CategoryPageRebuilder()
    rebuilder.rebuild_all_categories()
