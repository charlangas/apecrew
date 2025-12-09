#!/usr/bin/env python3
"""
Check the largest inline style tags for layout CSS
"""

from pathlib import Path
from bs4 import BeautifulSoup


def check_inline_css():
    project_root = Path(__file__).parent.parent
    original_file = project_root / "original_products" / "ME732" / "index.html"

    # Read original
    with open(original_file, 'r', encoding='utf-8') as f:
        html = f.read()

    # Parse
    soup = BeautifulSoup(html, 'html.parser')

    # Get all style tags
    style_tags = soup.find_all('style')

    # Sort by size
    sorted_styles = sorted([(i, len(style.string or ''), style) for i, style in enumerate(style_tags)],
                          key=lambda x: x[1], reverse=True)

    print("="*80)
    print("LARGEST INLINE STYLE TAGS")
    print("="*80)

    # Check top 5 largest
    for i, size, style in sorted_styles[:5]:
        content = style.string or ''
        print(f"\nStyle tag #{i+1}: {size} characters")

        # Check if it contains ProductDetailPage
        if 'ProductDetailPage' in content:
            print("✓ Contains 'ProductDetailPage' CSS")

            # Extract ProductDetailPage rules
            import re
            pattern = r'\.ProductDetailPage[^{]*\{[^}]+\}'
            matches = re.findall(pattern, content)

            print(f"Found {len(matches)} ProductDetailPage rules:")
            for match in matches[:10]:
                print(f"  {match[:120]}...")
        else:
            # Show a sample
            print(f"Sample: {content[:200]}...")


if __name__ == "__main__":
    check_inline_css()
