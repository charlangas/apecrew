#!/usr/bin/env python3
"""
Detect people/fashion models in images using Claude Haiku API.
"""

import os
import json
import base64
from pathlib import Path
from dotenv import load_dotenv
import anthropic
from tqdm import tqdm


class PeopleDetector:
    def __init__(self, images_dir="../original", output_file="people_detection.json"):
        # Load environment variables
        load_dotenv()

        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key or self.api_key == "your_anthropic_api_key_here":
            raise ValueError(
                "ANTHROPIC_API_KEY not found or not set in .env file. "
                "Please add your API key to the .env file."
            )

        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.images_dir = Path(__file__).parent / images_dir
        self.output_file = Path(__file__).parent / output_file
        self.results = {}

    def get_image_files(self):
        """Find all image files in the original directory."""
        image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.JPG', '*.JPEG', '*.PNG']
        image_files = []

        for ext in image_extensions:
            image_files.extend(self.images_dir.rglob(ext))

        return sorted(image_files)

    def encode_image(self, image_path):
        """Encode image to base64."""
        with open(image_path, 'rb') as f:
            return base64.standard_b64encode(f.read()).decode('utf-8')

    def get_image_media_type(self, image_path):
        """Determine media type from file extension."""
        ext = image_path.suffix.lower()
        media_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
        }
        return media_types.get(ext, 'image/jpeg')

    def detect_person(self, image_path):
        """
        Use Claude Haiku to detect if image contains a person wearing clothing.
        Returns True if YES, False if NO, None if error.
        """
        try:
            # Encode image
            image_data = self.encode_image(image_path)
            media_type = self.get_image_media_type(image_path)

            # Call Claude API
            message = self.client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=10,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": media_type,
                                    "data": image_data,
                                },
                            },
                            {
                                "type": "text",
                                "text": "Does this image contain a person wearing clothing (like a fashion model)? Answer only YES or NO."
                            }
                        ],
                    }
                ],
            )

            # Parse response
            response_text = message.content[0].text.strip().upper()

            # Check for YES/NO
            if "YES" in response_text:
                return True
            elif "NO" in response_text:
                return False
            else:
                print(f"⚠️  Unexpected response for {image_path.name}: {response_text}")
                return None

        except Exception as e:
            print(f"\n✗ Error processing {image_path.name}: {e}")
            return None

    def process_images(self):
        """Process all images and detect people."""
        image_files = self.get_image_files()

        if not image_files:
            print("⚠️  No images found in the original directory.")
            return

        print(f"\n{'='*60}")
        print(f"Detecting people in {len(image_files)} images...")
        print(f"Using Claude Haiku API")
        print(f"{'='*60}\n")

        # Process each image with progress bar
        for image_path in tqdm(image_files, desc="Analyzing images", unit="img"):
            # Get relative path for cleaner JSON keys
            relative_path = str(image_path.relative_to(self.images_dir.parent))

            # Detect person
            has_person = self.detect_person(image_path)

            # Store result
            if has_person is not None:
                self.results[relative_path] = has_person

        # Save results
        self.save_results()
        self.print_summary(len(image_files))

    def save_results(self):
        """Save results to JSON file."""
        with open(self.output_file, 'w') as f:
            json.dump(self.results, f, indent=2, sort_keys=True)

        print(f"\n✓ Results saved to: {self.output_file}")

    def print_summary(self, total_images):
        """Print summary of detection results."""
        images_with_people = sum(1 for v in self.results.values() if v is True)
        images_without_people = sum(1 for v in self.results.values() if v is False)
        errors = total_images - len(self.results)

        print(f"\n{'='*60}")
        print(f"SUMMARY")
        print(f"{'='*60}")
        print(f"Total images scanned:     {total_images}")
        print(f"Images with people:       {images_with_people}")
        print(f"Images without people:    {images_without_people}")
        print(f"Errors/skipped:           {errors}")
        print(f"\n✓ Found {images_with_people} images with people out of {total_images} total")
        print(f"{'='*60}\n")


def main():
    try:
        detector = PeopleDetector()
        detector.process_images()
    except ValueError as e:
        print(f"\n✗ Configuration Error: {e}\n")
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected Error: {e}\n")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
