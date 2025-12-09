#!/usr/bin/env python3
"""
Remove annoying modals, popups, and overlays from the site.
"""

from pathlib import Path
from bs4 import BeautifulSoup


def remove_modals():
    project_root = Path(__file__).parent.parent
    site_dir = project_root / "site"
    html_file = site_dir / "index.html"

    print(f"\n{'='*60}")
    print("Removing Modals and Overlays")
    print(f"{'='*60}\n")

    # Read HTML
    with open(html_file, 'r', encoding='utf-8') as f:
        html = f.read()

    soup = BeautifulSoup(html, 'html.parser')

    removed_count = 0

    # First, specifically remove the WelcomeMat modal
    # Find all divs with WelcomeMat in the class
    for div in soup.find_all('div'):
        if div.get('class'):
            classes = ' '.join(div.get('class'))
            if 'WelcomeMatContainer__welcomemat' in classes:
                div.decompose()
                removed_count += 1
                print(f"Removed WelcomeMat modal with classes: {classes}")
                break

    # Remove the global overlay
    for div in soup.find_all('div'):
        if div.get('class'):
            classes = ' '.join(div.get('class'))
            if 'GlobalContainer__overlay' in classes:
                div.decompose()
                removed_count += 1
                print(f"Removed global overlay with classes: {classes}")
                break

    # Remove Clarip DNS manager (Do Not Sell/Share modal)
    for div in soup.find_all('div'):
        if div.get('class'):
            classes = ' '.join(div.get('class'))
            if 'clarip-dns-manager' in classes:
                div.decompose()
                removed_count += 1
                print(f"Removed Clarip DNS manager with classes: {classes}")
                break

    # Remove elements by common modal/overlay patterns
    modal_selectors = [
        # Class-based selectors
        {'class_': lambda x: x and any(term in ' '.join(x) for term in [
            'modal', 'Modal', 'popup', 'Popup', 'overlay', 'Overlay',
            'dialog', 'Dialog', 'banner', 'Banner', 'notification',
            'cookie', 'Cookie', 'consent', 'Consent', 'signup', 'SignUp',
            'welcomemat', 'WelcomeMat'
        ]) if x else False},
        # ID-based selectors
        {'id': lambda x: x and any(term in x.lower() for term in [
            'modal', 'popup', 'overlay', 'dialog', 'banner',
            'cookie', 'consent', 'signup', 'newsletter'
        ])},
        # Aria-modal elements
        {'attrs': {'aria-modal': 'true'}},
        # Role=dialog elements
        {'attrs': {'role': 'dialog'}},
    ]

    # Remove elements matching modal patterns
    for selector in modal_selectors:
        elements = soup.find_all('div', **selector)
        for elem in elements:
            # Check if it contains the shipping text or other modal content
            text = elem.get_text()
            if any(phrase in text for phrase in [
                'SHIPS ALL',
                'Around the World',
                'Sign up',
                'Newsletter',
                'Cookie',
                'Accept',
                'Decline'
            ]) or len(text) < 500:  # Small modals
                elem.decompose()
                removed_count += 1

    # Remove specific problematic elements
    # Email signup modals
    for elem in soup.find_all(['form', 'div'], {'class': lambda x: x and 'email' in ' '.join(x).lower()}):
        if 'subscribe' in elem.get_text().lower() or 'newsletter' in elem.get_text().lower():
            elem.decompose()
            removed_count += 1

    # Add CSS to hide any remaining modals/overlays
    hide_modals_style = soup.new_tag('style')
    hide_modals_style.string = '''
        /* Hide WelcomeMat specifically */
        [class*="WelcomeMatContainer"],
        [class*="welcomemat"],
        [class*="GlobalContainer__overlay"],
        [class*="GlobalContainer__modal"] {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }

        /* Hide Clarip DNS manager (Do Not Sell/Share modal) */
        .clarip-dns-manager,
        [class*="clarip"],
        #clarip-dns-manager-component {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }

        /* Hide all modals and overlays */
        [class*="modal"],
        [class*="Modal"],
        [class*="popup"],
        [class*="Popup"],
        [class*="overlay"],
        [class*="Overlay"],
        [class*="dialog"],
        [class*="Dialog"],
        [role="dialog"],
        [aria-modal="true"],
        .ReactModalPortal,
        #modal-root,
        [class*="cookie"],
        [class*="Cookie"],
        [class*="consent"],
        [class*="Consent"],
        [class*="banner"]:not(img):not([class*="hero"]),
        [class*="Banner"]:not(img):not([class*="hero"]) {
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }

        /* Ensure body can scroll */
        body {
            overflow: auto !important;
            position: static !important;
        }

        /* Remove backdrop overlays */
        [class*="backdrop"],
        [class*="Backdrop"],
        [class*="scrim"] {
            display: none !important;
        }

        /* Hide newsletter signups */
        [class*="newsletter"],
        [class*="Newsletter"],
        [class*="signup"],
        [class*="SignUp"],
        [class*="email-capture"] {
            display: none !important;
        }
    '''

    if soup.head:
        soup.head.append(hide_modals_style)

    print(f"Removed {removed_count} modal/overlay elements")
    print("Added CSS to hide any remaining popups")

    # Write back
    with open(html_file, 'w', encoding='utf-8') as f:
        f.write(str(soup))

    print(f"\n{'='*60}")
    print("✓ Modals removed!")
    print(f"{'='*60}\n")
    print("Refresh your browser to see the changes")


if __name__ == "__main__":
    remove_modals()
