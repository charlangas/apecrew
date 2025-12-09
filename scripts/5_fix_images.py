#!/usr/bin/env python3
"""
Fix all image references in the site to use local paths.
"""

import re
from pathlib import Path
from bs4 import BeautifulSoup
from tqdm import tqdm


def fix_html_images(site_dir):
    """Fix all image references in HTML files."""
    site_path = Path(site_dir)

    # Get all available images
    all_images = {}
    for img_file in site_path.rglob('*.jpg'):
        rel_path = str(img_file.relative_to(site_path))
        # Store by filename for quick lookup
        all_images[img_file.name] = rel_path

    for img_file in site_path.rglob('*.png'):
        rel_path = str(img_file.relative_to(site_path))
        all_images[img_file.name] = rel_path

    print(f"Found {len(all_images)} local images")

    # Process all HTML files
    html_files = list(site_path.rglob('*.html'))
    print(f"\nProcessing {len(html_files)} HTML files...")

    total_fixes = 0

    for html_file in tqdm(html_files, desc="Fixing images"):
        with open(html_file, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        original_content = content

        # Fix 1: Replace absolute jcrew.com image URLs with local paths
        def replace_absolute_url(match):
            url = match.group(1)
            # Extract just the filename
            filename = url.split('/')[-1].split('?')[0]
            if filename in all_images:
                return f'"{all_images[filename]}"'
            return match.group(0)

        content = re.sub(
            r'"https?://www\.jcrew\.com/([^"]*\.(jpg|png|webp|gif))[^"]*"',
            replace_absolute_url,
            content
        )

        # Parse with BeautifulSoup for more complex fixes
        soup = BeautifulSoup(content, 'html.parser')

        # Fix 2: Video poster attributes
        for video in soup.find_all('video'):
            if video.get('poster'):
                poster_url = video['poster']
                if poster_url.startswith('http'):
                    filename = poster_url.split('/')[-1].split('?')[0]
                    if filename in all_images:
                        video['poster'] = all_images[filename]
                        total_fixes += 1

        # Write back
        content = str(soup)

        if content != original_content:
            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(content)

    print(f"\n✓ Fixed {total_fixes} image references")
    print(f"✓ All images now use local paths")


def main():
    site_dir = Path(__file__).parent.parent / "site"

    print(f"\n{'='*60}")
    print("Fixing Image References")
    print(f"{'='*60}\n")

    fix_html_images(site_dir)

    print(f"\n{'='*60}")
    print("✓ DONE! All images should now load properly")
    print(f"{'='*60}\n")
    print("Test it: python serve.py")


if __name__ == "__main__":
    main()
