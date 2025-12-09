#!/usr/bin/env python3
"""
Detect people in product images using Claude Haiku
"""

import os
import json
import base64
from pathlib import Path
from anthropic import Anthropic
from dotenv import load_dotenv
from tqdm import tqdm


class ProductPeopleDetector:
    def __init__(self):
        load_dotenv()
        self.client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        self.project_root = Path(__file__).parent.parent

    def detect_people_in_image(self, image_path):
        """Use Claude Haiku to detect if image contains people"""
        with open(image_path, 'rb') as f:
            image_data = base64.standard_b64encode(f.read()).decode('utf-8')

        ext = image_path.suffix.lower()
        media_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.webp': 'image/webp',
            '.gif': 'image/gif'
        }
        media_type = media_types.get(ext, 'image/jpeg')

        message = self.client.messages.create(
            model="claude-3-haiku-20240307",
            max_tokens=10,
            messages=[{
                "role": "user",
                "content": [{
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": image_data,
                    },
                }, {
                    "type": "text",
                    "text": "Does this image contain a person wearing clothing (like a fashion model)? Answer only YES or NO."
                }]
            }]
        )

        response = message.content[0].text.strip().upper()
        return 'YES' in response

    def process_product(self, product_dir):
        """Process all images in a product directory"""
        product_id = product_dir.name
        images_dir = product_dir / "images"

        if not images_dir.exists():
            return

        print(f"\nProcessing: {product_id}")

        image_files = []
        for ext in ['*.jpg', '*.jpeg', '*.png', '*.webp']:
            image_files.extend(images_dir.glob(ext))

        results = {
            'product_id': product_id,
            'images': {}
        }

        has_people_count = 0
        for image_file in tqdm(image_files, desc=f"  {product_id}", leave=False):
            try:
                has_people = self.detect_people_in_image(image_file)
                results['images'][image_file.name] = has_people
                if has_people:
                    has_people_count += 1
            except Exception as e:
                print(f"Error: {image_file.name}: {e}")
                results['images'][image_file.name] = None

        # Save results
        results_file = product_dir / "people_detection.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)

        print(f"  ✓ {has_people_count}/{len(image_files)} with people")

    def process_all_products(self):
        """Process all product directories"""
        products_dir = self.project_root / "original_products"

        if not products_dir.exists():
            print(f"Products directory not found: {products_dir}")
            return

        product_dirs = [d for d in products_dir.iterdir() if d.is_dir()]

        print(f"\n{'='*60}")
        print(f"Detecting People in {len(product_dirs)} Products")
        print(f"{'='*60}\n")

        for product_dir in product_dirs:
            self.process_product(product_dir)

        print(f"\n{'='*60}")
        print("✓ People detection complete!")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    detector = ProductPeopleDetector()
    detector.process_all_products()
