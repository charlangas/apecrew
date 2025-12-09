#!/usr/bin/env python3
"""
Detect people in category page images using Claude Haiku
"""

import os
import json
import base64
from pathlib import Path
from anthropic import Anthropic
from dotenv import load_dotenv
from tqdm import tqdm


class CategoryPeopleDetector:
    def __init__(self):
        load_dotenv()
        self.client = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        self.project_root = Path(__file__).parent.parent

    def detect_people_in_image(self, image_path):
        """Use Claude Haiku to detect if image contains people"""
        # Read and encode image
        with open(image_path, 'rb') as f:
            image_data = base64.standard_b64encode(f.read()).decode('utf-8')

        # Determine media type
        ext = image_path.suffix.lower()
        media_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.webp': 'image/webp',
            '.gif': 'image/gif'
        }
        media_type = media_types.get(ext, 'image/jpeg')

        # Ask Claude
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

    def process_category(self, category_dir):
        """Process all images in a category directory"""
        category_name = category_dir.name
        images_dir = category_dir / "images"

        if not images_dir.exists():
            print(f"No images directory found in {category_dir}")
            return

        print(f"\n{'='*60}")
        print(f"Processing: {category_name}")
        print(f"{'='*60}\n")

        # Get all images
        image_files = []
        for ext in ['*.jpg', '*.jpeg', '*.png', '*.webp']:
            image_files.extend(images_dir.glob(ext))

        print(f"Found {len(image_files)} images")

        # Detect people
        results = {
            'category': category_name,
            'images': {}
        }

        has_people_count = 0
        no_people_count = 0
        error_count = 0

        for image_file in tqdm(image_files, desc="Detecting people"):
            try:
                has_people = self.detect_people_in_image(image_file)
                results['images'][image_file.name] = has_people

                if has_people:
                    has_people_count += 1
                else:
                    no_people_count += 1

            except Exception as e:
                print(f"Error processing {image_file.name}: {e}")
                results['images'][image_file.name] = None
                error_count += 1

        # Save results
        results_file = category_dir / "people_detection.json"
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)

        print(f"\n✓ Images with people: {has_people_count}")
        print(f"✓ Images without people: {no_people_count}")
        print(f"✓ Errors: {error_count}")
        print(f"✓ Results saved to: {results_file}")

    def process_all_categories(self):
        """Process all category directories"""
        categories_dir = self.project_root / "original_categories"

        if not categories_dir.exists():
            print(f"Categories directory not found: {categories_dir}")
            return

        # Find all category directories
        category_dirs = [d for d in categories_dir.iterdir() if d.is_dir()]

        print(f"\nFound {len(category_dirs)} categories to process")

        for category_dir in category_dirs:
            self.process_category(category_dir)

        print(f"\n{'='*60}")
        print("✓ People detection complete for all categories!")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    detector = CategoryPeopleDetector()
    detector.process_all_categories()
