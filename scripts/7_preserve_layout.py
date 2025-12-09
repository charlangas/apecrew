#!/usr/bin/env python3
"""
Create a static version of J.Crew site that preserves the exact layout
but removes broken JavaScript and uses monkeyfied images.
"""

import re
from pathlib import Path
from bs4 import BeautifulSoup


def create_static_jcrew():
    project_root = Path(__file__).parent.parent

    # Use the fully-rendered HTML from browser
    rendered_html = project_root / "original_full" / "index.html"
    site_dir = project_root / "site"

    print(f"\n{'='*60}")
    print("Creating Static J.Crew Site with Monkeys")
    print(f"{'='*60}\n")

    # Read HTML
    print("Reading fully-rendered HTML...")
    with open(rendered_html, 'r', encoding='utf-8') as f:
        html = f.read()

    soup = BeautifulSoup(html, 'html.parser')

    print("Removing problematic scripts...")
    # Remove scripts that try to dynamically load content
    scripts_to_remove = []
    for script in soup.find_all('script'):
        src = script.get('src', '')
        # Keep Next.js framework but remove external trackers and dynamic loaders
        if any(domain in src for domain in [
            'dynatrace.com',
            'googletagmanager.com',
            'cnstrc.com',
            'clarip.com',
            'apply.syf.com',
            'proxy.jcrew.com',
            'builder.io'
        ]):
            scripts_to_remove.append(script)

        # Remove inline scripts that try to fetch data
        if not script.get('src') and script.string:
            code = script.string
            if any(keyword in code for keyword in [
                'builder.io',
                'fetch(',
                'XMLHttpRequest',
                '__NEXT_DATA__'  # Keep this one actually
            ]) and '__NEXT_DATA__' not in code:
                scripts_to_remove.append(script)

    for script in scripts_to_remove:
        script.decompose()

    print(f"Removed {len(scripts_to_remove)} problematic scripts")

    print("Fixing image paths...")
    # Fix all image sources
    img_count = 0
    for img in soup.find_all('img'):
        for attr in ['src', 'data-src']:
            if img.get(attr):
                old_src = img[attr]
                new_src = fix_image_path(old_src)
                if new_src != old_src:
                    img[attr] = new_src
                    img_count += 1

        # Fix srcset
        if img.get('srcset'):
            srcset = img['srcset']
            # Skip if empty or just whitespace
            if srcset and srcset.strip():
                parts = []
                for item in srcset.split(','):
                    item = item.strip()
                    if item:
                        words = item.split()
                        if words:
                            url = fix_image_path(words[0])
                            descriptor = ' '.join(words[1:]) if len(words) > 1 else ''
                            parts.append(f"{url} {descriptor}".strip())
                img['srcset'] = ', '.join(parts) if parts else ''

    print(f"Fixed {img_count} image references")

    # Fix video posters
    video_count = 0
    for video in soup.find_all('video'):
        if video.get('poster'):
            old_poster = video['poster']
            new_poster = fix_image_path(old_poster)
            if new_poster != old_poster:
                video['poster'] = new_poster
                video_count += 1

    print(f"Fixed {video_count} video posters")

    # Fix CSS background images in style attributes
    for element in soup.find_all(style=True):
        style = element['style']
        element['style'] = re.sub(
            r'url\([\'"]?([^\'"()]+)[\'"]?\)',
            lambda m: f'url({fix_image_path(m.group(1))})',
            style
        )

    # Fix CSS links
    for link in soup.find_all('link', rel='stylesheet'):
        if link.get('href'):
            link['href'] = fix_css_path(link['href'])

    # Add a style to hide Builder.io loading placeholders
    hide_loaders = soup.new_tag('style')
    hide_loaders.string = '''
        /* Hide Builder.io loading placeholders */
        .builder-loading {
            display: none !important;
        }

        /* Ensure images display */
        .akamai-img {
            opacity: 1 !important;
        }

        /* Fix any hidden content */
        [data-builder-component] {
            display: block !important;
        }
    '''
    if soup.head:
        soup.head.append(hide_loaders)

    # Write the new HTML
    output_path = site_dir / "index.html"
    print(f"\nWriting to {output_path}...")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(str(soup))

    print(f"\n{'='*60}")
    print("✓ Static J.Crew site created!")
    print(f"✓ Preserved original layout and CSS")
    print(f"✓ Removed {len(scripts_to_remove)} broken scripts")
    print(f"✓ Fixed {img_count} image paths")
    print(f"{'='*60}\n")
    print("Test it: python serve.py")
    print("Open: http://localhost:8000/\n")


def fix_image_path(url):
    """Convert image URL to local path."""
    if not url or url.startswith(('data:', 'javascript:', 'mailto:', '#')):
        return url

    # Convert absolute J.Crew URLs to relative
    url = re.sub(r'^https?://www\.jcrew\.com/', '', url)
    url = re.sub(r'^//www\.jcrew\.com/', '', url)

    # Remove leading slash
    if url.startswith('/'):
        url = url[1:]

    # Keep external URLs as-is
    if url.startswith(('http://', 'https://', '//')):
        return url

    return url


def fix_css_path(url):
    """Fix CSS file paths."""
    if not url or url.startswith(('data:', 'javascript:', '#')):
        return url

    # Convert to local path
    url = re.sub(r'^https?://[^/]+/', '', url)
    url = re.sub(r'^//[^/]+/', '', url)

    # Remove leading slash
    if url.startswith('/'):
        url = url[1:]

    # Keep external CDN URLs (fonts, etc) as external
    if 'typekit' in url or 'fonts' in url:
        if not url.startswith('http'):
            url = 'https://use.typekit.net/' + url.split('/')[-1]

    return url


if __name__ == "__main__":
    create_static_jcrew()
