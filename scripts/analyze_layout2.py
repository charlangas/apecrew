#!/usr/bin/env python3
"""
Analyze product page layout structure - broader search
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
    print("TOP LEVEL BODY STRUCTURE")
    print("="*80)

    body = soup.find('body')
    if body:
        # Get direct children
        children = [c for c in body.children if hasattr(c, 'name')]
        print(f"\nBody has {len(children)} direct children")

        for i, child in enumerate(children[:10]):
            classes = child.get('class', [])
            class_str = ' '.join(classes) if classes else 'NO_CLASS'
            child_id = child.get('id', 'NO_ID')
            print(f"\n{i+1}. <{child.name}> id='{child_id}' class='{class_str[:60]}'")

            # Look for main content indicators
            if child.name == 'div' and (child_id.startswith('__next') or 'app' in child_id.lower() or 'root' in child_id.lower()):
                print(f"   ^^ Likely main app container! Looking deeper...")

                # Get its children
                grandchildren = [c for c in child.children if hasattr(c, 'name')]
                for j, gc in enumerate(grandchildren[:5]):
                    gc_classes = gc.get('class', [])
                    gc_class_str = ' '.join(gc_classes) if gc_classes else 'NO_CLASS'
                    gc_id = gc.get('id', 'NO_ID')
                    print(f"   {j+1}. <{gc.name}> id='{gc_id}' class='{gc_class_str[:60]}'")

    print("\n" + "="*80)
    print("SEARCHING FOR IMAGE CONTAINERS")
    print("="*80)

    # Look for image galleries
    img_count = 0
    for tag in soup.find_all(['img', 'picture'], limit=20):
        parent = tag.parent
        if parent:
            parent_classes = parent.get('class', [])
            parent_class_str = ' '.join(parent_classes) if parent_classes else 'NO_CLASS'
            src = tag.get('src', tag.get('data-src', ''))[:80]
            print(f"\nImage in: <{parent.name}> class='{parent_class_str[:60]}'")
            print(f"  src: {src}")
            img_count += 1
            if img_count >= 5:
                break


if __name__ == "__main__":
    analyze_layout()
