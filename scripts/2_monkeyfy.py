#!/usr/bin/env python3
"""
Transform people in images into apes using Gemini 2.5 Flash Image API.
"""

import os
import json
import shutil
import time
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import google.generativeai as genai
from PIL import Image
from tqdm import tqdm


class Monkeyfier:
    def __init__(
        self,
        detection_file="people_detection.json",
        output_dir="../processed",
        log_file="monkeyfy_log.txt"
    ):
        # Load environment variables
        load_dotenv()

        self.api_key = os.getenv("GOOGLE_AI_API_KEY")
        if not self.api_key or self.api_key == "your_google_ai_api_key_here":
            raise ValueError(
                "GOOGLE_AI_API_KEY not found or not set in .env file. "
                "Please add your API key to the .env file."
            )

        # Configure Gemini
        genai.configure(api_key=self.api_key)
        # Use Gemini 2.5 Flash Image (Nano Banana) - supports image editing
        self.model = genai.GenerativeModel("gemini-2.5-flash-image")

        self.detection_file = Path(__file__).parent / detection_file
        self.output_dir = Path(__file__).parent / output_dir
        self.log_file = Path(__file__).parent / log_file
        self.project_root = Path(__file__).parent.parent

        # Statistics
        self.stats = {
            'total': 0,
            'monkeyfied': 0,
            'copied': 0,
            'errors': 0
        }

        # Load detection results
        self.load_detection_results()

        # Initialize log file
        self.init_log()

    def load_detection_results(self):
        """Load people detection results from JSON."""
        if not self.detection_file.exists():
            raise FileNotFoundError(
                f"Detection file not found: {self.detection_file}\n"
                "Please run 1.5_detect_people.py first."
            )

        with open(self.detection_file, 'r') as f:
            self.detections = json.load(f)

        print(f"✓ Loaded {len(self.detections)} image detections")

    def init_log(self):
        """Initialize log file."""
        with open(self.log_file, 'w') as f:
            f.write(f"Monkeyfy Log - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("="*60 + "\n\n")

    def log(self, message):
        """Write message to log file."""
        with open(self.log_file, 'a') as f:
            f.write(f"{message}\n")

    def monkeyfy_image(self, image_path):
        """
        Transform people in image to apes using Gemini API.
        Returns True if successful, False otherwise.
        """
        try:
            # Check if output already exists and is non-empty
            output_path = self.get_output_path(image_path)
            if output_path.exists() and output_path.stat().st_size > 0:
                self.log(f"SKIPPED: Already exists {image_path.name}")
                return True

            # Load image
            img = Image.open(image_path)

            # Call Gemini API with improved prompt
            prompt = "Transform the human in this photo into an ape from the original Planet of the Apes movie. If you can see a face, replace it with an ape face. If you can only see body parts like arms, legs, or hands without a face, give them ape-like features (hairy arms, ape hands, etc). Keep all clothing and pose exactly the same."

            response = self.model.generate_content([prompt, img])

            # Save the generated image
            output_path = self.get_output_path(image_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Extract image from response
            for part in response.parts:
                if part.inline_data is not None:
                    with open(output_path, 'wb') as f:
                        f.write(part.inline_data.data)
                    self.log(f"SUCCESS: Monkeyfied {image_path.name} -> {output_path}")
                    return True

            # If we get here, no image was found
            self.log(f"ERROR: No image data in response for {image_path.name}")
            return False

        except Exception as e:
            self.log(f"ERROR: Failed to monkeyfy {image_path.name}: {e}")
            return False

    def copy_image(self, image_path):
        """Copy image without modification."""
        try:
            output_path = self.get_output_path(image_path)

            # Check if already exists
            if output_path.exists() and output_path.stat().st_size > 0:
                self.log(f"SKIPPED: Already exists {image_path.name}")
                return True

            output_path.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy2(image_path, output_path)
            self.log(f"COPIED: {image_path.name} -> {output_path}")
            return True

        except Exception as e:
            self.log(f"ERROR: Failed to copy {image_path.name}: {e}")
            return False

    def get_output_path(self, input_path):
        """Get output path maintaining directory structure."""
        # Get relative path from project root
        try:
            relative_path = input_path.relative_to(self.project_root)
        except ValueError:
            # If not relative to project root, use just the filename
            relative_path = Path("processed") / input_path.name

        # Replace 'original' with 'processed' in path
        parts = list(relative_path.parts)
        if parts[0] == 'original':
            parts[0] = 'processed'

        return self.project_root / Path(*parts)

    def process_images(self):
        """Process all images based on detection results."""
        print(f"\n{'='*60}")
        print(f"Monkeyfying images...")
        print(f"Using Gemini 2.5 Flash Image (Nano Banana)")
        print(f"{'='*60}\n")

        self.stats['total'] = len(self.detections)

        # Process each image with progress bar
        for relative_path, has_people in tqdm(
            self.detections.items(),
            desc="Processing images",
            unit="img"
        ):
            # Get full path
            image_path = self.project_root / relative_path

            if not image_path.exists():
                self.log(f"WARNING: File not found: {image_path}")
                self.stats['errors'] += 1
                continue

            if has_people:
                # Transform with Gemini
                success = self.monkeyfy_image(image_path)
                if success:
                    self.stats['monkeyfied'] += 1
                else:
                    self.stats['errors'] += 1

                # Rate limiting - wait between API calls
                time.sleep(1)  # 1 second between requests

            else:
                # Just copy the image
                success = self.copy_image(image_path)
                if success:
                    self.stats['copied'] += 1
                else:
                    self.stats['errors'] += 1

        self.print_summary()

    def print_summary(self):
        """Print summary of processing results."""
        print(f"\n{'='*60}")
        print(f"SUMMARY")
        print(f"{'='*60}")
        print(f"Total images processed:   {self.stats['total']}")
        print(f"Images monkeyfied:        {self.stats['monkeyfied']}")
        print(f"Images copied:            {self.stats['copied']}")
        print(f"Errors:                   {self.stats['errors']}")
        print(f"\n✓ Log saved to: {self.log_file}")
        print(f"✓ Output directory: {self.output_dir.absolute()}")
        print(f"{'='*60}\n")

        # Write summary to log
        self.log(f"\n{'='*60}")
        self.log(f"FINAL SUMMARY")
        self.log(f"{'='*60}")
        self.log(f"Total images processed: {self.stats['total']}")
        self.log(f"Images monkeyfied: {self.stats['monkeyfied']}")
        self.log(f"Images copied: {self.stats['copied']}")
        self.log(f"Errors: {self.stats['errors']}")


def main():
    try:
        monkeyfier = Monkeyfier()
        monkeyfier.process_images()
    except ValueError as e:
        print(f"\n✗ Configuration Error: {e}\n")
        return 1
    except FileNotFoundError as e:
        print(f"\n✗ File Error: {e}\n")
        return 1
    except Exception as e:
        print(f"\n✗ Unexpected Error: {e}\n")
        import traceback
        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
