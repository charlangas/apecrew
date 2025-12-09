#!/usr/bin/env python3
"""
Transform people in category images into apes using Gemini 2.5 Flash Image
"""

import os
import json
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv
from tqdm import tqdm
from PIL import Image


class CategoryMonkeyfier:
    def __init__(self):
        load_dotenv()
        genai.configure(api_key=os.getenv('GOOGLE_AI_API_KEY'))
        self.model = genai.GenerativeModel("gemini-2.5-flash-image")
        self.project_root = Path(__file__).parent.parent

    def monkeyfy_image(self, input_path, output_path):
        """Transform people in image to apes"""
        # Open image
        img = Image.open(input_path)

        # Generate ape version with improved prompt
        response = self.model.generate_content([
            img,
            "Transform the human in this photo into an ape from the original Planet of the Apes movie. If you can see a face, replace it with an ape face. If you can only see body parts like arms, legs, or hands without a face, give them ape-like features (hairy arms, ape hands, etc). Keep all clothing and pose exactly the same."
        ])

        # Save the result
        for part in response.parts:
            if part.inline_data is not None:
                with open(output_path, 'wb') as f:
                    f.write(part.inline_data.data)
                return True

        return False

    def process_category(self, category_dir):
        """Process all images in a category"""
        category_name = category_dir.name
        images_dir = category_dir / "images"
        detection_file = category_dir / "people_detection.json"

        if not detection_file.exists():
            print(f"No detection results found for {category_name}")
            return

        print(f"\n{'='*60}")
        print(f"Monkeyfying: {category_name}")
        print(f"{'='*60}\n")

        # Load detection results
        with open(detection_file, 'r') as f:
            detection_data = json.load(f)

        # Create output directory
        processed_dir = self.project_root / "processed_categories" / category_name
        processed_dir.mkdir(parents=True, exist_ok=True)

        # Process images with people
        images_with_people = [
            name for name, has_people in detection_data['images'].items()
            if has_people
        ]

        print(f"Found {len(images_with_people)} images to monkeyfy")

        success_count = 0
        skip_count = 0
        error_count = 0

        for image_name in tqdm(images_with_people, desc="Monkeyfying"):
            input_path = images_dir / image_name
            output_path = processed_dir / image_name

            # Skip if already processed
            if output_path.exists() and output_path.stat().st_size > 0:
                skip_count += 1
                continue

            try:
                if self.monkeyfy_image(input_path, output_path):
                    success_count += 1
                else:
                    error_count += 1
                    print(f"Failed to monkeyfy {image_name}")
            except Exception as e:
                error_count += 1
                print(f"Error processing {image_name}: {e}")

        # Copy non-people images directly
        images_without_people = [
            name for name, has_people in detection_data['images'].items()
            if not has_people
        ]

        print(f"\nCopying {len(images_without_people)} images without people...")
        for image_name in images_without_people:
            input_path = images_dir / image_name
            output_path = processed_dir / image_name

            if not output_path.exists():
                import shutil
                shutil.copy2(input_path, output_path)

        print(f"\n✓ Successfully monkeyfied: {success_count}")
        print(f"✓ Skipped (already done): {skip_count}")
        print(f"✓ Errors: {error_count}")
        print(f"✓ Saved to: {processed_dir}")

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
        print("✓ Monkeyfication complete for all categories!")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    monkeyfier = CategoryMonkeyfier()
    monkeyfier.process_all_categories()
