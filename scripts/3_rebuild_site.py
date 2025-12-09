#!/usr/bin/env python3
"""
Rebuild the J.Crew site with monkeyfied images.
Creates a fully functional static site in the 'site' folder.
"""

import os
import re
import shutil
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from tqdm import tqdm


class SiteRebuilder:
    def __init__(self, original_dir="original", processed_dir="processed", site_dir="site"):
        self.project_root = Path(__file__).parent.parent
        self.original_dir = self.project_root / original_dir
        self.processed_dir = self.project_root / processed_dir
        self.site_dir = self.project_root / site_dir

        # Statistics
        self.stats = {
            'html_files': 0,
            'css_files': 0,
            'js_files': 0,
            'other_files': 0,
            'img_refs_updated': 0,
            'css_refs_updated': 0,
            'absolute_urls_converted': 0,
        }

        # Create site directory
        if self.site_dir.exists():
            shutil.rmtree(self.site_dir)
        self.site_dir.mkdir(parents=True, exist_ok=True)

    def get_relative_path_between(self, from_file, to_file):
        """
        Calculate relative path from one file to another.
        Both paths should be absolute paths within the site directory.
        """
        try:
            # Get the directory containing the from_file
            from_dir = from_file.parent if from_file.is_file() or not from_file.exists() else from_file

            # Calculate relative path
            rel_path = os.path.relpath(to_file, from_dir)
            return rel_path
        except (ValueError, AttributeError):
            return str(to_file)

    def normalize_url(self, url):
        """Convert various URL formats to a consistent local path."""
        if not url or url.startswith(('data:', 'javascript:', 'mailto:', '#', 'http://', 'https://')):
            # Check if it's a jcrew.com URL we should localize
            if url and url.startswith(('http://', 'https://')):
                parsed = urlparse(url)
                if 'jcrew.com' in parsed.netloc or 'typekit.net' in parsed.netloc or 'clarip.com' in parsed.netloc or 'builder.io' in parsed.netloc or 'syf.com' in parsed.netloc:
                    # Convert to local path
                    return parsed.netloc + parsed.path
                # External URL, keep as-is
                return url
            return url

        # Handle protocol-relative URLs
        if url.startswith('//'):
            parsed = urlparse('https:' + url)
            return parsed.netloc + parsed.path

        # Handle absolute paths (starting with /)
        if url.startswith('/'):
            # Remove leading slash and treat as relative to www.jcrew.com
            return 'www.jcrew.com' + url

        return url

    def get_asset_path_in_site(self, url, from_html_file):
        """
        Get the final path for an asset in the site folder and calculate
        the relative path from the HTML file to that asset.
        """
        normalized = self.normalize_url(url)

        # If it's still an external URL, return as-is
        if normalized.startswith(('http://', 'https://', 'data:', 'javascript:', 'mailto:', '#')):
            return normalized

        # Check if this asset exists in processed (for images)
        processed_path = self.processed_dir / normalized
        if processed_path.exists():
            site_asset_path = self.site_dir / normalized
            rel_path = self.get_relative_path_between(from_html_file, site_asset_path)
            self.stats['img_refs_updated'] += 1
            return rel_path

        # Check if it exists in original
        original_path = self.original_dir / normalized
        if original_path.exists():
            site_asset_path = self.site_dir / normalized
            rel_path = self.get_relative_path_between(from_html_file, site_asset_path)
            self.stats['absolute_urls_converted'] += 1
            return rel_path

        # Asset doesn't exist locally, return original URL
        return url

    def process_html_file(self, html_path):
        """Process an HTML file and update all references."""
        # Read HTML
        with open(html_path, 'r', encoding='utf-8', errors='ignore') as f:
            html_content = f.read()

        # Parse with BeautifulSoup
        soup = BeautifulSoup(html_content, 'html.parser')

        # Calculate output path
        rel_path = html_path.relative_to(self.original_dir)
        output_path = self.site_dir / rel_path
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Update all <img> tags
        for img in soup.find_all('img'):
            for attr in ['src', 'data-src']:
                if img.get(attr):
                    img[attr] = self.get_asset_path_in_site(img[attr], output_path)

            if img.get('srcset'):
                # Update srcset (format: "url1 1x, url2 2x")
                srcset_parts = []
                for item in img['srcset'].split(','):
                    parts = item.strip().split()
                    if parts:
                        url = self.get_asset_path_in_site(parts[0], output_path)
                        srcset_parts.append(url + (' ' + ' '.join(parts[1:]) if len(parts) > 1 else ''))
                img['srcset'] = ', '.join(srcset_parts)

        # Update all <link> tags (CSS files)
        for link in soup.find_all('link'):
            if link.get('href'):
                link['href'] = self.get_asset_path_in_site(link['href'], output_path)

        # Update all <script> tags
        for script in soup.find_all('script'):
            if script.get('src'):
                original_src = script['src']
                new_src = self.get_asset_path_in_site(original_src, output_path)
                # Keep external scripts as-is
                if not original_src.startswith(('data:', 'javascript:')) and new_src != original_src:
                    script['src'] = new_src

        # Update all <a> tags (keep external links, update internal ones)
        for a in soup.find_all('a'):
            if a.get('href'):
                href = a['href']
                # Only update if it looks like an internal asset
                if not href.startswith(('http://', 'https://', 'mailto:', 'tel:', '#', 'javascript:')):
                    a['href'] = self.get_asset_path_in_site(href, output_path)

        # Update inline styles with background images
        for element in soup.find_all(style=True):
            style = element['style']

            def replace_url(match):
                url = match.group(1).strip('\'"')
                new_url = self.get_asset_path_in_site(url, output_path)
                return f'url({new_url})'

            element['style'] = re.sub(r'url\([\'"]?([^\'"()]+)[\'"]?\)', replace_url, style)

        # Write updated HTML
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(str(soup))

        self.stats['html_files'] += 1

    def process_css_file(self, css_path):
        """Process a CSS file and update image references."""
        # Read CSS
        with open(css_path, 'r', encoding='utf-8', errors='ignore') as f:
            css_content = f.read()

        # Calculate output path
        rel_path = css_path.relative_to(self.original_dir)
        output_path = self.site_dir / rel_path
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Update all url() references
        def replace_url(match):
            url = match.group(1).strip('\'"')
            new_url = self.get_asset_path_in_site(url, output_path)
            if new_url != url:
                self.stats['css_refs_updated'] += 1
            return f'url({new_url})'

        updated_css = re.sub(r'url\([\'"]?([^\'"()]+)[\'"]?\)', replace_url, css_content)

        # Write updated CSS
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(updated_css)

        self.stats['css_files'] += 1

    def copy_file(self, file_path, dest_path):
        """Copy a file to destination."""
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(file_path, dest_path)

    def copy_all_assets(self):
        """Copy all assets from original and processed to site folder."""
        print("\nCopying all assets to site folder...")

        # Copy everything from original
        for file_path in tqdm(list(self.original_dir.rglob('*')), desc="Copying original assets"):
            if file_path.is_file():
                rel_path = file_path.relative_to(self.original_dir)
                dest_path = self.site_dir / rel_path

                # Skip if we'll process this file separately
                ext = file_path.suffix.lower()
                if ext in ['.html', '.htm', '.css']:
                    continue

                self.copy_file(file_path, dest_path)
                if ext == '.js':
                    self.stats['js_files'] += 1
                else:
                    self.stats['other_files'] += 1

        # Copy processed images (overwriting originals)
        for file_path in tqdm(list(self.processed_dir.rglob('*')), desc="Copying processed images"):
            if file_path.is_file():
                rel_path = file_path.relative_to(self.processed_dir)
                dest_path = self.site_dir / rel_path
                self.copy_file(file_path, dest_path)

    def rebuild_site(self):
        """Rebuild the entire site."""
        print(f"\n{'='*60}")
        print(f"Rebuilding J.Crew Monkey Edition Site")
        print(f"{'='*60}\n")

        # First, copy all assets
        self.copy_all_assets()

        # Get all HTML and CSS files from original directory
        html_files = list(self.original_dir.rglob('*.html')) + list(self.original_dir.rglob('*.htm'))
        css_files = list(self.original_dir.rglob('*.css'))

        print(f"\nProcessing {len(html_files)} HTML files and {len(css_files)} CSS files\n")

        # Process HTML files
        for html_path in tqdm(html_files, desc="Processing HTML files"):
            self.process_html_file(html_path)

        # Process CSS files
        for css_path in tqdm(css_files, desc="Processing CSS files"):
            self.process_css_file(css_path)

        self.print_summary()

    def print_summary(self):
        """Print summary of site rebuild."""
        print(f"\n{'='*60}")
        print(f"🐵 SITE REBUILD COMPLETE!")
        print(f"{'='*60}")
        print(f"HTML files processed:        {self.stats['html_files']}")
        print(f"CSS files processed:         {self.stats['css_files']}")
        print(f"JavaScript files copied:     {self.stats['js_files']}")
        print(f"Other files copied:          {self.stats['other_files']}")
        print(f"")
        print(f"Image references updated:    {self.stats['img_refs_updated']}")
        print(f"CSS image refs updated:      {self.stats['css_refs_updated']}")
        print(f"Absolute URLs converted:     {self.stats['absolute_urls_converted']}")
        print(f"")
        print(f"✓ Site output: {self.site_dir.absolute()}")
        print(f"")
        print(f"{'='*60}")
        print(f"To view the monkey edition:")
        print(f"  python serve.py")
        print(f"  Then open: http://localhost:8000/www.jcrew.com/")
        print(f"{'='*60}\n")


def main():
    try:
        rebuilder = SiteRebuilder()
        rebuilder.rebuild_site()

        # Create serve.py script
        create_server_script()

        return 0
    except Exception as e:
        print(f"\n✗ Error: {e}\n")
        import traceback
        traceback.print_exc()
        return 1


def create_server_script():
    """Create the serve.py script."""
    server_script = '''#!/usr/bin/env python3
"""
Simple HTTP server for the J.Crew Monkey Edition site.
"""

import http.server
import socketserver
import os
from pathlib import Path

PORT = 8000

# Change to site directory
site_dir = Path(__file__).parent / "site"
os.chdir(site_dir)

Handler = http.server.SimpleHTTPRequestHandler

print("\\n" + "="*60)
print("🐵 Monkey J.Crew running at http://localhost:8000")
print("   Homepage: http://localhost:8000/www.jcrew.com/")
print("="*60)
print("\\nPress Ctrl+C to stop the server\\n")

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\\n\\n🐵 Server stopped. Thanks for visiting Monkey J.Crew!\\n")
'''

    serve_path = Path(__file__).parent.parent / "serve.py"
    with open(serve_path, 'w') as f:
        f.write(server_script)

    # Make executable
    os.chmod(serve_path, 0o755)

    print(f"✓ Created serve.py script")


if __name__ == "__main__":
    exit(main())
