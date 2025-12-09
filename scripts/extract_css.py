#!/usr/bin/env python3
"""
Extract CSS rules for ProductDetailPage layout classes
"""

import re
from pathlib import Path
from bs4 import BeautifulSoup


def extract_css():
    project_root = Path(__file__).parent.parent
    original_file = project_root / "original_products" / "ME732" / "index.html"

    # Read original
    with open(original_file, 'r', encoding='utf-8') as f:
        html = f.read()

    # Parse
    soup = BeautifulSoup(html, 'html.parser')

    print("="*80)
    print("CSS RULES FOR PRODUCTDETAILPAGE LAYOUT")
    print("="*80)

    # Extract all CSS
    all_css = ""
    for style_tag in soup.find_all('style'):
        if style_tag.string:
            all_css += style_tag.string

    # Search for specific class rules
    classes_to_find = [
        'ProductDetailPage__columns___CnZ_y',
        'ProductDetailPage__left___W7i6y',
        'ProductDetailPage__right___PRY1d',
        'ProductDetailPage__is-sticky___VYula',
    ]

    for class_name in classes_to_find:
        # Find the CSS rule for this class
        # Pattern: .classname{...}
        pattern = rf'\.{re.escape(class_name)}\{{[^}}]+\}}'
        matches = re.findall(pattern, all_css)

        if matches:
            print(f"\n.{class_name}:")
            for match in matches:
                # Pretty print the CSS
                content = match[match.index('{')+1:match.rindex('}')]
                rules = content.split(';')
                for rule in rules:
                    if rule.strip():
                        print(f"  {rule.strip()};")
        else:
            print(f"\n.{class_name}: NOT FOUND")

    # Also search for media queries that might affect these classes
    print("\n" + "="*80)
    print("MEDIA QUERIES FOR THESE CLASSES")
    print("="*80)

    media_pattern = r'@media[^{]+\{[^}]*(?:ProductDetailPage__(?:columns|left|right))[^}]*\}'
    media_matches = re.findall(media_pattern, all_css)

    if media_matches:
        for match in media_matches[:5]:
            print(f"\n{match[:200]}...")
    else:
        print("\nNo media queries found (or pattern didn't match)")


if __name__ == "__main__":
    extract_css()
