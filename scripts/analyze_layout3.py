#!/usr/bin/env python3
"""
Analyze product page layout - focus on app-view
"""

from pathlib import Path
from bs4 import BeautifulSoup


def print_tree(element, depth=0, max_depth=4):
    """Print HTML tree structure"""
    if depth > max_depth:
        return

    # Skip text nodes
    if not hasattr(element, 'name') or not hasattr(element, 'get'):
        return

    indent = "  " * depth
    classes = element.get('class', [])
    class_str = ' '.join(classes) if classes else ''
    elem_id = element.get('id', '')

    # Format output
    id_part = f"id='{elem_id}'" if elem_id else ''
    class_part = f"class='{class_str[:50]}...'" if len(class_str) > 50 else f"class='{class_str}'" if class_str else ''
    parts = [p for p in [id_part, class_part] if p]
    attrs = ' ' + ' '.join(parts) if parts else ''

    print(f"{indent}<{element.name}{attrs}>")

    # Print children
    children = [c for c in element.children if hasattr(c, 'name')]
    for child in children[:8]:  # Limit children shown
        print_tree(child, depth + 1, max_depth)


def analyze_layout():
    project_root = Path(__file__).parent.parent
    original_file = project_root / "original_products" / "ME732" / "index.html"

    # Read original
    with open(original_file, 'r', encoding='utf-8') as f:
        original_html = f.read()

    # Parse
    soup = BeautifulSoup(original_html, 'html.parser')

    print("="*80)
    print("APP-VIEW STRUCTURE")
    print("="*80)

    app_view = soup.find('div', id='app-view')
    if app_view:
        print_tree(app_view, max_depth=5)

    print("\n" + "="*80)
    print("SEARCHING FOR PRODUCT IMAGES (s7-img-facade)")
    print("="*80)

    # Find product images
    img_containers = []
    for img in soup.find_all('img', limit=50):
        src = img.get('src', '') or img.get('data-src', '')
        if 's7-img-facade' in src:
            # Get parent container structure
            parent = img.parent
            parents_chain = []
            current = parent
            for _ in range(4):
                if current:
                    classes = current.get('class', [])
                    class_str = ' '.join(classes)[:40] if classes else 'NO_CLASS'
                    parents_chain.append(f"{current.name}.{class_str}")
                    current = current.parent
                else:
                    break

            print(f"\nProduct image path: {' < '.join(reversed(parents_chain))}")
            print(f"  Image src: {src[:80]}")

            if len(img_containers) >= 3:
                break
            img_containers.append(parent)


if __name__ == "__main__":
    analyze_layout()
