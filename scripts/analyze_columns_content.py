#!/usr/bin/env python3
"""
Analyze what's actually in the left and right columns
"""

from pathlib import Path
from bs4 import BeautifulSoup


def analyze_columns():
    project_root = Path(__file__).parent.parent
    original_file = project_root / "original_products" / "ME732" / "index.html"

    # Read original
    with open(original_file, 'r', encoding='utf-8') as f:
        html = f.read()

    # Parse
    soup = BeautifulSoup(html, 'html.parser')

    left_col = soup.find('div', class_=lambda x: x and 'ProductDetailPage__left' in x)
    right_col = soup.find('div', class_=lambda x: x and 'ProductDetailPage__right' in x)

    print("="*80)
    print("LEFT COLUMN CONTENT")
    print("="*80)

    if left_col:
        # Find major sections
        print("\nDirect children:")
        children = [c for c in left_col.children if hasattr(c, 'name')]
        for i, child in enumerate(children, 1):
            classes = ' '.join(child.get('class', []))[:60]
            print(f"{i}. <{child.name}> class='{classes}'")

            # Check for specific content types
            if child.find('img'):
                img_count = len(child.find_all('img'))
                print(f"   → Contains {img_count} images")

            if child.find('button') or child.find(class_=lambda x: x and 'button' in ' '.join(x).lower()):
                print(f"   → Contains buttons")

            if child.find(class_=lambda x: x and ('price' in ' '.join(x).lower() or 'title' in ' '.join(x).lower())):
                print(f"   → Contains product info (price/title)")

    print("\n" + "="*80)
    print("RIGHT COLUMN CONTENT")
    print("="*80)

    if right_col:
        # Find major sections
        print("\nDirect children:")
        children = [c for c in right_col.children if hasattr(c, 'name')]
        for i, child in enumerate(children, 1):
            classes = ' '.join(child.get('class', []))[:60]
            print(f"{i}. <{child.name}> class='{classes}'")

            # Check for specific content types
            if child.find('img'):
                img_count = len(child.find_all('img'))
                print(f"   → Contains {img_count} images")

            if child.find('button') or child.find(class_=lambda x: x and 'button' in ' '.join(x).lower()):
                button_count = len(child.find_all('button'))
                print(f"   → Contains {button_count} buttons")

            if child.find(class_=lambda x: x and ('price' in ' '.join(x).lower() or 'title' in ' '.join(x).lower())):
                print(f"   → Contains product info (price/title)")

            # Look for add to bag
            if child.find(string=lambda x: x and 'add to bag' in x.lower()):
                print(f"   → Contains 'Add to Bag' text")


if __name__ == "__main__":
    analyze_columns()
