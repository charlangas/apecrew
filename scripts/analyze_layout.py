#!/usr/bin/env python3
"""
Analyze product page layout structure
"""

from pathlib import Path
from bs4 import BeautifulSoup


def analyze_layout():
    project_root = Path(__file__).parent.parent
    original_file = project_root / "original_products" / "ME732" / "index.html"
    site_file = project_root / "site" / "products" / "ME732" / "index.html"

    # Read original
    with open(original_file, 'r', encoding='utf-8') as f:
        original_html = f.read()

    # Read site version
    with open(site_file, 'r', encoding='utf-8') as f:
        site_html = f.read()

    # Parse
    original_soup = BeautifulSoup(original_html, 'html.parser')
    site_soup = BeautifulSoup(site_html, 'html.parser')

    print("="*80)
    print("ORIGINAL PRODUCT PAGE STRUCTURE")
    print("="*80)

    # Find main product container
    for div in original_soup.find_all('div', limit=100):
        classes = div.get('class', [])
        class_str = ' '.join(classes) if classes else ''

        # Look for product-related containers
        if any(keyword in class_str.lower() for keyword in ['productdetail', 'product-detail', 'pdp', 'product__']):
            print(f"\nFound container: {class_str[:100]}")

            # Look at immediate children
            children = [c for c in div.children if hasattr(c, 'name')][:5]
            for child in children:
                child_classes = child.get('class', [])
                child_class_str = ' '.join(child_classes) if child_classes else ''
                print(f"  - Child: <{child.name}> class='{child_class_str[:80]}'")

    print("\n" + "="*80)
    print("SITE PRODUCT PAGE STRUCTURE")
    print("="*80)

    # Find main product container
    for div in site_soup.find_all('div', limit=100):
        classes = div.get('class', [])
        class_str = ' '.join(classes) if classes else ''

        # Look for product-related containers
        if any(keyword in class_str.lower() for keyword in ['productdetail', 'product-detail', 'pdp', 'product__']):
            print(f"\nFound container: {class_str[:100]}")

            # Look at immediate children
            children = [c for c in div.children if hasattr(c, 'name')][:5]
            for child in children:
                child_classes = child.get('class', [])
                child_class_str = ' '.join(child_classes) if child_classes else ''
                print(f"  - Child: <{child.name}> class='{child_class_str[:80]}'")

    # Search for layout-related styles
    print("\n" + "="*80)
    print("SEARCHING FOR GRID/FLEX LAYOUTS")
    print("="*80)

    # Check for CSS Grid or Flexbox
    for style_tag in original_soup.find_all('style', limit=10):
        style_content = style_tag.string or ''
        if 'display: grid' in style_content or 'display: flex' in style_content:
            print(f"\nFound layout CSS (first 500 chars):")
            print(style_content[:500])
            break


if __name__ == "__main__":
    analyze_layout()
