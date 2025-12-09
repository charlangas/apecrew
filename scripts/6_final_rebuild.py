#!/usr/bin/env python3
"""
Final comprehensive rebuild using:
- Fully-rendered HTML from browser scrape
- All monkeyfied images
- Proper path fixing for GitHub Pages
"""

import re
import shutil
from pathlib import Path
from bs4 import BeautifulSoup
from tqdm import tqdm


def rebuild_site():
    project_root = Path(__file__).parent.parent

    # Directories
    rendered_html = project_root / "original_full" / "index.html"
    processed_images = project_root / "processed"
    original_images = project_root / "original"
    site_dir = project_root / "site"

    print(f"\n{'='*60}")
    print("Final Site Rebuild")
    print(f"{'='*60}\n")

    # Clean and create site directory
    if site_dir.exists():
        shutil.rmtree(site_dir)
    site_dir.mkdir(parents=True)

    # Read the fully-rendered HTML
    print("Loading fully-rendered HTML...")
    with open(rendered_html, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # Copy all images to site
    print("\nCopying all images...")

    # First copy processed (monkeyfied) images
    if processed_images.exists():
        for img_file in tqdm(list(processed_images.rglob('*')), desc="Copying monkeyfied images"):
            if img_file.is_file():
                rel_path = img_file.relative_to(processed_images)
                dest = site_dir / rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(img_file, dest)

    # Then copy any missing images from original
    if original_images.exists():
        for img_file in tqdm(list(original_images.rglob('*')), desc="Copying original assets"):
            if img_file.is_file():
                rel_path = img_file.relative_to(original_images)
                dest = site_dir / rel_path

                # Only copy if doesn't exist (don't overwrite monkeyfied)
                if not dest.exists():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(img_file, dest)

    # Parse and fix HTML
    print("\nFixing HTML paths...")
    soup = BeautifulSoup(html_content, 'html.parser')

    # Remove scripts that try to load external dynamic content
    for script in soup.find_all('script', src=True):
        src = script.get('src', '')
        if 'builder.io' in src or 'dynatrace' in src or 'googletagmanager' in src:
            script.decompose()

    # Fix image paths
    for img in soup.find_all('img'):
        for attr in ['src', 'data-src']:
            if img.get(attr):
                img[attr] = fix_path(img[attr])

        if img.get('srcset'):
            # Fix srcset
            srcset_parts = []
            for item in img['srcset'].split(','):
                parts = item.strip().split()
                if parts:
                    url = fix_path(parts[0])
                    srcset_parts.append(url + (' ' + ' '.join(parts[1:]) if len(parts) > 1 else ''))
            img['srcset'] = ', '.join(srcset_parts) if srcset_parts else ''

    # Fix video posters
    for video in soup.find_all('video'):
        if video.get('poster'):
            video['poster'] = fix_path(video['poster'])

    # Fix CSS links
    for link in soup.find_all('link', href=True):
        link['href'] = fix_path(link['href'])

    # Fix inline styles with background images
    for element in soup.find_all(style=True):
        style = element['style']
        element['style'] = re.sub(
            r'url\([\'"]?([^\'"()]+)[\'"]?\)',
            lambda m: f'url({fix_path(m.group(1))})',
            style
        )

    # Write index.html
    print("\nWriting index.html...")
    with open(site_dir / "index.html", 'w', encoding='utf-8') as f:
        f.write(str(soup))

    # Create README
    create_readme(site_dir)

    print(f"\n{'='*60}")
    print("✓ Site rebuilt successfully!")
    print(f"✓ Location: {site_dir.absolute()}")
    print(f"{'='*60}\n")
    print("To test: python serve.py")
    print("Then open: http://localhost:8000/\n")


def fix_path(url):
    """Fix a URL/path to be relative and local."""
    if not url or url.startswith(('data:', 'javascript:', 'mailto:', '#')):
        return url

    # Convert absolute URLs to relative
    if url.startswith('https://www.jcrew.com/'):
        url = url.replace('https://www.jcrew.com/', '')
    elif url.startswith('http://www.jcrew.com/'):
        url = url.replace('http://www.jcrew.com/', '')
    elif url.startswith('//www.jcrew.com/'):
        url = url.replace('//www.jcrew.com/', '')
    elif url.startswith('/'):
        url = url[1:]  # Remove leading slash

    # Skip external URLs
    if url.startswith(('http://', 'https://', '//')):
        return url

    return url


def create_readme(site_dir):
    """Create README."""
    readme = '''# J.Crew Monkey Edition 🐵

Fashion meets Planet of the Apes! All models replaced with stylish apes using AI.

## View Locally
```bash
python serve.py
```

Then open: http://localhost:8000/

## Deploy to GitHub Pages
1. Push the `site` folder to a GitHub repository
2. Enable GitHub Pages in Settings → Pages
3. Set source to main branch

## Tech Stack
- Claude Haiku for people detection
- Gemini 2.5 Flash Image for ape transformation
- Selenium for dynamic content scraping
- Python for automation

---
*Parody project for educational purposes*
'''
    with open(site_dir / 'README.md', 'w') as f:
        f.write(readme)


if __name__ == "__main__":
    rebuild_site()
