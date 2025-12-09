#!/usr/bin/env python3
"""
Analyze the ProductDetailPage__columns structure
"""

from pathlib import Path
from bs4 import BeautifulSoup


def analyze_layout():
    project_root = Path(__file__).parent.parent
    original_file = project_root / "original_products" / "ME732" / "index.html"

    # Read original
    with open(original_file, 'r', encoding='utf-8') as f:
        original_html = f.read()

    # Parse
    soup = BeautifulSoup(original_html, 'html.parser')

    print("="*80)
    print("PRODUCTDETAILPAGE__COLUMNS STRUCTURE")
    print("="*80)

    # Find the columns div
    columns_div = soup.find('div', class_=lambda x: x and 'ProductDetailPage__columns' in x)

    if columns_div:
        print(f"\nFound: {columns_div.get('class')}\n")

        # Get direct children
        children = [c for c in columns_div.children if hasattr(c, 'name') and hasattr(c, 'get')]

        print(f"This div has {len(children)} direct children:\n")

        for i, child in enumerate(children):
            classes = child.get('class', [])
            class_str = ' '.join(classes)
            elem_id = child.get('id', '')
            print(f"{i+1}. <{child.name}>")
            print(f"   id: {elem_id if elem_id else 'NO_ID'}")
            print(f"   class: {class_str[:80]}")

            # Check if it contains images
            img_count = len(child.find_all('img'))
            if img_count > 0:
                print(f"   ✓ Contains {img_count} images")
                # Find the container with class
                img_container = child.find('div', class_=lambda x: x and 'ProductRevampedScroll' in ' '.join(x))
                if img_container:
                    img_classes = img_container.get('class', [])
                    print(f"   ✓ Image container class: {' '.join(img_classes)[:80]}")

            # Check for product info indicators (price, title, add to bag, etc.)
            price_elem = child.find(class_=lambda x: x and 'price' in ' '.join(x).lower())
            title_elem = child.find(class_=lambda x: x and 'title' in ' '.join(x).lower())
            button_elem = child.find('button')

            if price_elem or title_elem or button_elem:
                print(f"   ✓ Contains product info:")
                if price_elem:
                    print(f"      - Price element found")
                if title_elem:
                    print(f"      - Title element found")
                if button_elem:
                    print(f"      - Button found (likely 'Add to Bag')")

            print()

    # Check CSS for the columns layout
    print("="*80)
    print("CHECKING FOR COLUMNS CSS")
    print("="*80)

    for style_tag in soup.find_all('style'):
        content = style_tag.string or ''
        if 'ProductDetailPage__columns' in content:
            # Find the rule
            import re
            pattern = r'\.ProductDetailPage__columns[^{]*\{[^}]+\}'
            matches = re.findall(pattern, content)
            for match in matches[:3]:
                print(f"\n{match}")


if __name__ == "__main__":
    analyze_layout()
