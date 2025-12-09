#!/usr/bin/env python3
"""
Find CSS link tags in the HTML
"""

from pathlib import Path
from bs4 import BeautifulSoup


def find_css():
    project_root = Path(__file__).parent.parent
    original_file = project_root / "original_products" / "ME732" / "index.html"

    # Read original
    with open(original_file, 'r', encoding='utf-8') as f:
        html = f.read()

    # Parse
    soup = BeautifulSoup(html, 'html.parser')

    print("="*80)
    print("CSS LINK TAGS")
    print("="*80)

    # Find all link tags
    link_tags = soup.find_all('link', rel='stylesheet')

    print(f"\nFound {len(link_tags)} stylesheet links:\n")

    for i, link in enumerate(link_tags, 1):
        href = link.get('href', '')
        print(f"{i}. {href}")

    # Also check for any style tags
    print("\n" + "="*80)
    print("INLINE STYLE TAGS")
    print("="*80)

    style_tags = soup.find_all('style')
    print(f"\nFound {len(style_tags)} inline style tags")

    # Check sizes
    for i, style in enumerate(style_tags, 1):
        content = style.string or ''
        print(f"{i}. Size: {len(content)} characters")
        # Check if it mentions ProductDetailPage
        if 'ProductDetailPage' in content:
            print(f"   ✓ Contains 'ProductDetailPage' references")

    # Check if CSS files actually exist locally
    print("\n" + "="*80)
    print("CHECKING LOCAL CSS FILES")
    print("="*80)

    product_dir = project_root / "original_products" / "ME732"

    for link in link_tags[:5]:
        href = link.get('href', '')
        if href and not href.startswith('http'):
            # Try to find the file
            possible_path = product_dir / href.lstrip('/')
            if possible_path.exists():
                print(f"✓ Found: {href}")
            else:
                print(f"✗ Missing: {href}")


if __name__ == "__main__":
    find_css()
