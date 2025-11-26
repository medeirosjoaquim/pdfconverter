#!/usr/bin/env python3
"""Convert images to PowerPoint presentation (one image per slide)."""

import argparse
import glob
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches


def images_to_pptx(image_paths: list[str], output_path: str, full_slide: bool = True) -> None:
    """
    Create PowerPoint with one image per slide.
    
    Args:
        image_paths: List of image file paths
        output_path: Output .pptx file path
        full_slide: If True, stretch images to fill slide
    """
    prs = Presentation()
    prs.slide_width = Inches(13.333)  # 16:9 aspect ratio
    prs.slide_height = Inches(7.5)
    
    blank_layout = prs.slide_layouts[6]  # Blank slide
    
    for img_path in sorted(image_paths):
        slide = prs.slides.add_slide(blank_layout)
        
        if full_slide:
            slide.shapes.add_picture(
                img_path,
                left=Inches(0),
                top=Inches(0),
                width=prs.slide_width,
                height=prs.slide_height
            )
        else:
            # Center image, preserving aspect ratio
            slide.shapes.add_picture(img_path, left=Inches(0.5), top=Inches(0.5))
    
    prs.save(output_path)
    print(f"Created {output_path} with {len(image_paths)} slides")


def main():
    parser = argparse.ArgumentParser(description="Convert images to PowerPoint slides")
    parser.add_argument("images", nargs="+", help="Image files or glob pattern (e.g., '*.jpg')")
    parser.add_argument("-o", "--output", default="output.pptx", help="Output file (default: output.pptx)")
    parser.add_argument("--preserve-aspect", action="store_true", help="Preserve aspect ratio instead of stretching")
    
    args = parser.parse_args()
    
    # Expand glob patterns
    image_files = []
    for pattern in args.images:
        expanded = glob.glob(pattern)
        if expanded:
            image_files.extend(expanded)
        elif Path(pattern).exists():
            image_files.append(pattern)
        else:
            print(f"Warning: No files matching '{pattern}'")
    
    if not image_files:
        print("Error: No image files found")
        return 1
    
    images_to_pptx(image_files, args.output, full_slide=not args.preserve_aspect)
    return 0


if __name__ == "__main__":
    exit(main())
