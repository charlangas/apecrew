#!/usr/bin/env python3
"""
Rebuild product pages with monkeyfied images
"""

import re
import shutil
from pathlib import Path
from bs4 import BeautifulSoup


def rebuild_products():
    project_root = Path(__file__).parent.parent
    original_dir = project_root / "original_products"
    processed_dir = project_root / "processed_products"
    site_dir = project_root / "site" / "products"
    site_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n{'='*60}")
    print("Rebuilding Product Pages")
    print(f"{'='*60}\n")

    for product_dir in original_dir.iterdir():
        if not product_dir.is_dir():
            continue

        product_id = product_dir.name
        html_file = product_dir / "index.html"

        if not html_file.exists():
            continue

        print(f"Rebuilding: {product_id}")

        # Read HTML
        with open(html_file, 'r', encoding='utf-8') as f:
            html = f.read()

        # Get available images
        processed_product = processed_dir / product_id
        available_images = {}
        if processed_product.exists():
            for img_file in processed_product.iterdir():
                if img_file.is_file():
                    # Map s7-img-facade IDs to our files
                    # e.g., "01_CP314_DM9630_d3.jpg" -> "CP314_DM9630_d3"
                    name = img_file.name
                    # Remove numbered prefix and extension
                    parts = name.split('_', 1)  # Split on first underscore
                    if len(parts) > 1:
                        base_name = parts[1].rsplit('.', 1)[0]  # Remove extension
                        available_images[base_name] = name
                    else:
                        # If no prefix, just remove extension
                        base_name = name.rsplit('.', 1)[0]
                        available_images[base_name] = name

        # Create product directory in site
        product_site_dir = site_dir / product_id
        product_site_dir.mkdir(exist_ok=True)

        # Copy all processed images
        if processed_product.exists():
            for img_file in processed_product.iterdir():
                if img_file.is_file():
                    shutil.copy2(img_file, product_site_dir / img_file.name)

        soup = BeautifulSoup(html, 'html.parser')

        # Fix s7-img-facade URLs to point to local images
        img_count = 0
        for img in soup.find_all('img'):
            for attr in ['src', 'data-src']:
                if img.get(attr) and 's7-img-facade' in img.get(attr):
                    url = img[attr]
                    # Extract product code from s7-img-facade URL
                    match = re.search(r's7-img-facade/([^?]+)', url)
                    if match:
                        img_id = match.group(1)
                        if img_id in available_images:
                            img[attr] = f"/products/{product_id}/{available_images[img_id]}"
                            img_count += 1

            # Fix srcset
            if img.get('srcset') and 's7-img-facade' in img['srcset']:
                parts = []
                for item in img['srcset'].split(','):
                    item = item.strip()
                    if item:
                        words = item.split()
                        if words and 's7-img-facade' in words[0]:
                            match = re.search(r's7-img-facade/([^?]+)', words[0])
                            if match:
                                img_id = match.group(1)
                                if img_id in available_images:
                                    url = f"/products/{product_id}/{available_images[img_id]}"
                                    descriptor = ' '.join(words[1:]) if len(words) > 1 else ''
                                    parts.append(f"{url} {descriptor}".strip())
                        else:
                            parts.append(item)
                img['srcset'] = ', '.join(parts) if parts else ''

        # Add modal-blocking CSS
        hide_modals_style = soup.new_tag('style')
        hide_modals_style.string = '''
            [class*="WelcomeMatContainer"], [class*="GlobalContainer__overlay"],
            .clarip-dns-manager, [class*="modal"], [role="dialog"] {
                display: none !important;
            }
            body { overflow: auto !important; }
        '''
        if soup.head:
            soup.head.append(hide_modals_style)

        # Add product layout fix CSS
        layout_fix_link = soup.new_tag('link', rel='stylesheet', href='/product-layout-fix.css')
        if soup.head:
            soup.head.append(layout_fix_link)

        # Write HTML
        output_html = product_site_dir / "index.html"
        with open(output_html, 'w', encoding='utf-8') as f:
            f.write(str(soup))

        print(f"  ✓ Fixed {img_count} images")

    print(f"\n{'='*60}")
    print("✓ Product pages rebuilt!")
    print(f"✓ Location: {site_dir}")
    print(f"{'='*60}\n")
    print("Test them:")
    for d in site_dir.iterdir():
        if d.is_dir():
            print(f"  http://localhost:8000/products/{d.name}/")


if __name__ == "__main__":
    rebuild_products()
