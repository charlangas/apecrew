#!/usr/bin/env python3
"""
Analyze TopInfo content in detail
"""

from pathlib import Path
from bs4 import BeautifulSoup


def analyze_topinfo():
    project_root = Path(__file__).parent.parent
    original_file = project_root / "original_products" / "ME732" / "index.html"

    # Read original
    with open(original_file, 'r', encoding='utf-8') as f:
        html = f.read()

    # Parse
    soup = BeautifulSoup(html, 'html.parser')

    topinfo = soup.find('div', class_=lambda x: x and 'TopInfo__content' in x)

    print("="*80)
    print("TOP INFO CONTENT BREAKDOWN")
    print("="*80)

    if topinfo:
        children = [c for c in topinfo.children if hasattr(c, 'name')]

        print(f"\nFound {len(children)} direct children:\n")

        for i, child in enumerate(children, 1):
            classes = ' '.join(child.get('class', []))[:70]
            print(f"\n{i}. <{child.name}> class='{classes}'")

            # Get all text
            text = child.get_text(strip=True)[:100]
            if text:
                print(f"   Text: {text}...")

            # Check what this section contains
            if child.find('h1'):
                print(f"   → Product Title (H1)")

            price_elem = child.find(class_=lambda x: x and 'price' in ' '.join(x).lower())
            if price_elem:
                price_text = price_elem.get_text(strip=True)
                print(f"   → Price: {price_text}")

            if child.find('select') or child.find(class_=lambda x: x and 'size' in ' '.join(x).lower()):
                print(f"   → Size selector")

            if child.find('button'):
                buttons = child.find_all('button')
                for btn in buttons:
                    btn_text = btn.get_text(strip=True)
                    if btn_text:
                        print(f"   → Button: {btn_text[:40]}")

            img_count = len(child.find_all('img'))
            if img_count > 0:
                print(f"   → Contains {img_count} images")

    # Also check the photos div
    print("\n" + "="*80)
    print("PHOTOS DIV CONTENT")
    print("="*80)

    photos = soup.find('div', class_=lambda x: x and 'ProductDetailPage__photos' in x)

    if photos:
        children = [c for c in photos.children if hasattr(c, 'name')]

        print(f"\nFound {len(children)} direct children:\n")

        for i, child in enumerate(children[:5], 1):
            classes = ' '.join(child.get('class', []))[:70]
            print(f"{i}. <{child.name}> class='{classes}'")

            img_count = len(child.find_all('img'))
            if img_count > 0:
                print(f"   → Contains {img_count} images")


if __name__ == "__main__":
    analyze_topinfo()
