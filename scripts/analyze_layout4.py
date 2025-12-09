#!/usr/bin/env python3
"""
Analyze the ProductDetailPage__row structure specifically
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
    print("PRODUCTDETAILPAGE__ROW STRUCTURE")
    print("="*80)

    # Find the row div
    row_div = soup.find('div', class_=lambda x: x and 'ProductDetailPage__row' in x)

    if row_div:
        print(f"\nFound: {row_div.get('class')}\n")

        # Get direct children
        children = [c for c in row_div.children if hasattr(c, 'name') and hasattr(c, 'get')]

        print(f"This div has {len(children)} direct children:\n")

        for i, child in enumerate(children):
            classes = child.get('class', [])
            class_str = ' '.join(classes)
            elem_id = child.get('id', '')
            print(f"{i+1}. <{child.name}>")
            print(f"   id: {elem_id if elem_id else 'NO_ID'}")
            print(f"   class: {class_str if class_str else 'NO_CLASS'}")

            # Check if it contains images
            images = child.find_all('img', limit=3)
            if images:
                print(f"   ✓ Contains {len(child.find_all('img'))} images")

            # Check for product info indicators
            if child.find(class_=lambda x: x and ('price' in ' '.join(x).lower() or 'title' in ' '.join(x).lower())):
                print(f"   ✓ Contains product info (price/title)")

            print()

    # Also check for any inline styles or style tags that affect layout
    print("="*80)
    print("CHECKING FOR LAYOUT CSS")
    print("="*80)

    if row_div:
        # Check inline styles
        if row_div.get('style'):
            print(f"\nInline style: {row_div['style']}")

        # Look for associated style tags
        for style_tag in soup.find_all('style'):
            content = style_tag.string or ''
            if 'ProductDetailPage__row' in content:
                # Extract just the relevant rule
                lines = content.split('\n')
                for i, line in enumerate(lines):
                    if 'ProductDetailPage__row' in line:
                        # Print context around it
                        start = max(0, i-2)
                        end = min(len(lines), i+10)
                        print(f"\n{''.join(lines[start:end])[:500]}")
                        break
                break


if __name__ == "__main__":
    analyze_layout()
