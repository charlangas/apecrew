#!/usr/bin/env python3
"""
Restructure the site for GitHub Pages / Netlify deployment.
Moves www.jcrew.com content to root and ensures all images load.
"""

import os
import re
import shutil
from pathlib import Path
from bs4 import BeautifulSoup
from tqdm import tqdm


class GitHubSiteBuilder:
    def __init__(self, site_dir="site"):
        self.project_root = Path(__file__).parent.parent
        self.site_dir = self.project_root / site_dir
        self.temp_dir = self.project_root / "temp_site"

        # Stats
        self.stats = {
            'files_moved': 0,
            'html_updated': 0,
            'css_updated': 0,
            'images_found': 0,
        }

    def restructure_for_github(self):
        """Move www.jcrew.com content to root and update all paths."""
        print(f"\n{'='*60}")
        print("Restructuring site for GitHub Pages / Netlify")
        print(f"{'='*60}\n")

        # Create temp directory
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
        self.temp_dir.mkdir()

        # Copy www.jcrew.com content to root
        print("Moving www.jcrew.com to root...")
        jcrew_dir = self.site_dir / "www.jcrew.com"

        if jcrew_dir.exists():
            for item in tqdm(list(jcrew_dir.rglob('*')), desc="Copying to root"):
                if item.is_file():
                    rel_path = item.relative_to(jcrew_dir)
                    dest = self.temp_dir / rel_path
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(item, dest)
                    self.stats['files_moved'] += 1

        # Copy other CDN assets to assets folder
        print("\nCopying CDN assets...")
        for cdn_dir in ['use.typekit.net', 'cdn.clarip.com', 'cdn.builder.io', 'apply.syf.com']:
            cdn_path = self.site_dir / cdn_dir
            if cdn_path.exists():
                dest = self.temp_dir / "assets" / cdn_dir
                if cdn_path.is_dir():
                    shutil.copytree(cdn_path, dest, dirs_exist_ok=True)
                    self.stats['files_moved'] += 1

        # Update HTML files
        print("\nUpdating HTML files...")
        for html_file in tqdm(list(self.temp_dir.rglob('*.html')), desc="Updating HTML"):
            self.update_html_file(html_file)
            self.stats['html_updated'] += 1

        # Update CSS files
        print("\nUpdating CSS files...")
        for css_file in tqdm(list(self.temp_dir.rglob('*.css')), desc="Updating CSS"):
            self.update_css_file(css_file)
            self.stats['css_updated'] += 1

        # Replace site directory
        print("\nFinalizing...")
        shutil.rmtree(self.site_dir)
        shutil.move(self.temp_dir, self.site_dir)

        # Create README
        self.create_readme()

        # Update serve.py
        self.update_serve_script()

        self.print_summary()

    def update_html_file(self, html_path):
        """Update an HTML file to use root-relative paths."""
        with open(html_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        soup = BeautifulSoup(content, 'html.parser')

        # Calculate depth (how many levels deep from root)
        depth = len(html_path.relative_to(self.temp_dir).parts) - 1
        prefix = "../" * depth if depth > 0 else "./"

        # Update CSS links
        for link in soup.find_all('link', href=True):
            href = link['href']
            if href.startswith('../use.typekit.net'):
                link['href'] = prefix + 'assets/use.typekit.net' + href.split('use.typekit.net')[1]
            elif href.startswith('../cdn.clarip.com'):
                link['href'] = prefix + 'assets/cdn.clarip.com' + href.split('cdn.clarip.com')[1]
            elif href.startswith('../cdn.builder.io'):
                link['href'] = prefix + 'assets/cdn.builder.io' + href.split('cdn.builder.io')[1]
            elif href.startswith('../apply.syf.com'):
                link['href'] = prefix + 'assets/apply.syf.com' + href.split('apply.syf.com')[1]

        # Update image tags
        for img in soup.find_all('img', src=True):
            src = img['src']
            if src.startswith('../cdn.builder.io'):
                img['src'] = prefix + 'assets/cdn.builder.io' + src.split('cdn.builder.io')[1]
                self.stats['images_found'] += 1

        # Update video poster attributes
        for video in soup.find_all('video', poster=True):
            poster = video['poster']
            # Poster is likely a relative path already, keep it
            if not poster.startswith(('http://', 'https://', 'data:')):
                self.stats['images_found'] += 1

        # Write updated HTML
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(str(soup))

    def update_css_file(self, css_path):
        """Update CSS file paths."""
        with open(css_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        # Calculate depth
        depth = len(css_path.relative_to(self.temp_dir).parts) - 1
        prefix = "../" * depth if depth > 0 else "./"

        # Update url() references to CDN assets
        def replace_url(match):
            url = match.group(1).strip('\'"')
            if url.startswith('../use.typekit.net'):
                return f'url({prefix}assets/use.typekit.net{url.split("use.typekit.net")[1]})'
            elif url.startswith('../cdn.clarip.com'):
                return f'url({prefix}assets/cdn.clarip.com{url.split("cdn.clarip.com")[1]})'
            return match.group(0)

        updated = re.sub(r'url\([\'"]?([^\'"()]+)[\'"]?\)', replace_url, content)

        with open(css_path, 'w', encoding='utf-8') as f:
            f.write(updated)

    def create_readme(self):
        """Create README for GitHub."""
        readme = '''# J.Crew Monkey Edition 🐵

A parody version of J.Crew's website where all fashion models have been replaced with stylish apes using AI.

## What is this?

This project uses:
- **Claude Haiku** to detect people in images
- **Gemini 2.5 Flash Image** to transform models into Planet of the Apes style apes
- Custom Python scripts to rebuild the site

All apes are wearing the original J.Crew clothing in the same poses!

## View the Site

Visit the live site at: [Your GitHub Pages URL]

Or run locally:
```bash
python serve.py
```

Then open: http://localhost:8000

## Credits

- Original content © J.Crew
- AI transformations by Anthropic Claude & Google Gemini
- Built as a fun AI/web scraping experiment

---

**Disclaimer**: This is a parody/educational project. All trademarks belong to their respective owners.
'''

        with open(self.site_dir / 'README.md', 'w') as f:
            f.write(readme)

    def update_serve_script(self):
        """Update serve.py for new structure."""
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
print("   Homepage: http://localhost:8000/")
print("="*60)
print("\\nPress Ctrl+C to stop the server\\n")

with socketserver.TCPServer(("", PORT), Handler) as httpd:
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\\n\\n🐵 Server stopped. Thanks for visiting Monkey J.Crew!\\n")
'''

        serve_path = self.project_root / "serve.py"
        with open(serve_path, 'w') as f:
            f.write(server_script)
        os.chmod(serve_path, 0o755)

    def print_summary(self):
        """Print summary."""
        print(f"\n{'='*60}")
        print("🎉 GITHUB-READY SITE CREATED!")
        print(f"{'='*60}")
        print(f"Files moved to root:     {self.stats['files_moved']}")
        print(f"HTML files updated:      {self.stats['html_updated']}")
        print(f"CSS files updated:       {self.stats['css_updated']}")
        print(f"")
        print(f"✓ Site ready at: {self.site_dir.absolute()}")
        print(f"✓ README.md created")
        print(f"")
        print(f"{'='*60}")
        print("NEXT STEPS:")
        print("1. Test locally:")
        print("   python serve.py")
        print("")
        print("2. Deploy to GitHub Pages:")
        print("   cd site")
        print("   git init")
        print("   git add .")
        print("   git commit -m 'Initial commit'")
        print("   git branch -M main")
        print("   git remote add origin <your-repo-url>")
        print("   git push -u origin main")
        print("")
        print("3. Enable GitHub Pages in repo settings")
        print("   (Settings > Pages > Source: main branch)")
        print(f"{'='*60}\n")


def main():
    try:
        builder = GitHubSiteBuilder()
        builder.restructure_for_github()
        return 0
    except Exception as e:
        print(f"\n✗ Error: {e}\n")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    exit(main())
