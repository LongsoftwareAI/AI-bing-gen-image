#!/usr/bin/env python3
"""
Bing Image Creator - Local Application
Generate images using Bing Image Creator (DALL-E 3)
"""

import argparse
import os
from datetime import date

from config import Config, load_prompts
from bing_image_creator import BingImageCreator
from utils import print_colored_text


def main():
    parser = argparse.ArgumentParser(
        description="Generate images using Bing Image Creator (DALL-E 3)"
    )
    parser.add_argument(
        "-c", "--cookie",
        type=str,
        help="Bing _U cookie value (overrides config.yaml)"
    )
    parser.add_argument(
        "-p", "--prompts-file",
        type=str,
        default="prompts.txt",
        help="Path to prompts file (default: prompts.txt)"
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        help="Output folder (default: output)"
    )
    parser.add_argument(
        "--prompt",
        type=str,
        help="Single prompt to generate (overrides prompts file)"
    )
    parser.add_argument(
        "--no-headless",
        action="store_true",
        help="Run browser in visible mode (not headless)"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="Path to config file (default: config.yaml)"
    )
    
    args = parser.parse_args()
    
    # Load configuration
    config = Config(args.config)
    
    # Get cookies
    if args.cookie:
        cookies = [args.cookie]
    else:
        cookies = config.get_cookies()
    
    if not cookies:
        print_colored_text("Error: No cookies found!", "red")
        print_colored_text("Please provide a cookie via:", "yellow")
        print_colored_text("  1. --cookie argument", "yellow")
        print_colored_text("  2. config.yaml file", "yellow")
        return 1
    
    # Get prompts
    if args.prompt:
        prompts = [args.prompt]
    else:
        prompts = load_prompts(args.prompts_file)
    
    if not prompts:
        print_colored_text(f"Error: No prompts found in '{args.prompts_file}'!", "red")
        print_colored_text("Please add prompts to the file (one per line).", "yellow")
        return 1
    
    # Get output folder
    output_folder = args.output or config.get_output_folder()
    current_date = date.today().strftime("%Y-%m-%d")
    output_folder_with_date = os.path.join(output_folder, current_date)
    os.makedirs(output_folder_with_date, exist_ok=True)
    
    # Get headless setting
    headless = not args.no_headless and config.get_headless()
    
    # Print info
    print_colored_text("=" * 60, "cyan")
    print_colored_text("  Bing Image Creator - DALL-E 3", "magenta")
    print_colored_text("=" * 60, "cyan")
    print_colored_text(f"Prompts: {len(prompts)}", "green")
    print_colored_text(f"Output folder: {output_folder_with_date}", "green")
    print_colored_text(f"Cookies available: {len(cookies)}", "green")
    print_colored_text(f"Headless mode: {headless}", "green")
    print_colored_text("=" * 60, "cyan")
    
    # Process each prompt
    for i, prompt in enumerate(prompts, 1):
        prompt = prompt.strip()
        if not prompt:
            continue
        
        # Rotate through cookies
        cookie_index = (i - 1) % len(cookies)
        current_cookie = cookies[cookie_index]
        
        print_colored_text(f"\nProcessing prompt {i}/{len(prompts)}...", "yellow")
        
        creator = BingImageCreator(
            prompts=prompt,
            cookie_value=current_cookie,
            save_folder=output_folder_with_date,
            headless=headless
        )
        creator.run()
    
    print_colored_text("\n" + "=" * 60, "cyan")
    print_colored_text("  All done!", "green")
    print_colored_text("=" * 60, "cyan")
    return 0


if __name__ == "__main__":
    exit(main())
