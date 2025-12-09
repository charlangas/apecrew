#!/usr/bin/env python3
"""
Transform people in product images into apes using Gemini 2.5 Flash Image
"""

import os
import json
import shutil
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv
from tqdm import tqdm
from PIL import Image


class ProductMonkeyfier:
    def __init__(self):
        load_dotenv()
        genai.configure(api_key=os.getenv('GOOGLE_AI_API_KEY'))
        self.model = genai.GenerativeModel("gemini-2.5-flash-image")
        self.project_root = Path(__file__).parent.parent

    def monkeyfy_image(self, input_path, output_path):
        """Transform people in image to apes"""
        img = Image.open(input_path)
        response = self.model.generate_content([
            img,
            "Transform the human in this photo into an ape from the original Planet of the Apes movie. If you can see a face, replace it with an ape face. If you can only see body parts like arms, legs, or hands without a face, give them ape-like features (hairy arms, ape hands, etc). Keep all clothing and pose exactly the same."
        ])

        for part in response.parts:
            if part.inline_data is not None:
                with open(output_path, 'wb') as f:
                    f.write(part.inline_data.data)
                return True
        return False

    def process_product(self, product_dir):
        """Process all images in a product"""
        product_id = product_dir.name
        images_dir = product_dir / "images"
        detection_file = product_dir / "people_detection.json"

        if not detection_file.exists():
            return

        with open(detection_file, 'r') as f:
            detection_data = json.load(f)

        processed_dir = self.project_root / "processed_products" / product_id
        processed_dir.mkdir(parents=True, exist_ok=True)

        images_with_people = [
            name for name, has_people in detection_data['images'].items()
            if has_people
        ]

        if not images_with_people:
            return

        print(f"\n{product_id}: {len(images_with_people)} images")

        for image_name in tqdm(images_with_people, desc=f"  {product_id}", leave=False):
            input_path = images_dir / image_name
            output_path = processed_dir / image_name

            if output_path.exists() and output_path.stat().st_size > 0:
                continue

            try:
                self.monkeyfy_image(input_path, output_path)
            except Exception as e:
                print(f"  Error: {image_name}: {e}")

        # Copy non-people images
        images_without_people = [
            name for name, has_people in detection_data['images'].items()
            if not has_people
        ]
        for image_name in images_without_people:
            input_path = images_dir / image_name
            output_path = processed_dir / image_name
            if not output_path.exists():
                shutil.copy2(input_path, output_path)

    def process_all_products(self):
        """Process all products"""
        products_dir = self.project_root / "original_products"
        product_dirs = [d for d in products_dir.iterdir() if d.is_dir()]

        print(f"\n{'='*60}")
        print(f"Monkeyfying {len(product_dirs)} Products")
        print(f"{'='*60}")

        for product_dir in product_dirs:
            self.process_product(product_dir)

        print(f"\n{'='*60}")
        print("✓ Monkeyfication complete!")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    monkeyfier = ProductMonkeyfier()
    monkeyfier.process_all_products()
