# Bing Image Creator using DALL-E 3

import os
import time
import base64
import json
import requests
from datetime import datetime
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from seleniumbase import Driver
from urllib.parse import urlparse, urlunparse
import piexif
from PIL import Image as PILImage

from utils import print_colored_text, sanitize_filename, generate_random_string


class BingImageCreator:
    """Bing Image Creator class for generating images using DALL-E 3."""
    
    # Mapping from GUI values to web selectors
    MODEL_SELECTORS = {
        "DALL-E 3": "#m_opts_dalle",
        "MAI Image 1": "#m_opts_maiimage1", 
        "GPT-4o": "#m_opts_gpt4o",
    }
    
    RATIO_SELECTORS = {
        "1:1 (Vuông)": "#ar_opts_1_1",
        "7:4 (Ngang)": "#ar_opts_7_4",
        "4:7 (Dọc)": "#ar_opts_4_7",
    }
    
    def __init__(self, prompts, cookie_value=None, cookies_file=None, save_folder="images", 
                 headless=True, model="DALL-E 3", aspect_ratio="1:1 (Vuông)", reference_image=None):
        self.prompts = prompts if isinstance(prompts, list) else [prompts]
        self.cookie_value = cookie_value
        self.cookies_file = cookies_file
        self.save_folder = save_folder
        self.current_prompt = ""
        self.headless = headless
        self.model = model
        self.aspect_ratio = aspect_ratio
        self.reference_image = reference_image  # Path to image for editing
        self.last_output_folder = None  # Store output folder path for GUI
        self.driver = None
    
    def _init_driver(self):
        """Initialize the Selenium driver."""
        if self.headless:
            self.driver = Driver(headless2=True)
        else:
            self.driver = Driver(headless=False)
    
    def set_prompts(self, new_prompts):
        """Set new prompts."""
        self.prompts = new_prompts if isinstance(new_prompts, list) else [new_prompts]
    
    def set_save_folder(self, new_save_folder):
        """Set new save folder."""
        self.save_folder = new_save_folder
    
    def navigate_to_bing_create_page(self):
        """Navigate to Bing Image Creator page."""
        self.driver.get("https://www.bing.com/images/create")
    
    def set_cookie(self):
        """Set cookies for authentication."""
        # Try to load cookies from JSON file first
        if self.cookies_file and os.path.exists(self.cookies_file):
            try:
                with open(self.cookies_file, 'r', encoding='utf-8') as f:
                    cookies = json.load(f)
                
                for cookie in cookies:
                    try:
                        # Build cookie dict with required fields
                        cookie_dict = {
                            "name": cookie.get("name"),
                            "value": cookie.get("value"),
                            "domain": cookie.get("domain", ".bing.com"),
                            "path": cookie.get("path", "/"),
                        }
                        if cookie.get("secure"):
                            cookie_dict["secure"] = True
                        
                        self.driver.add_cookie(cookie_dict)
                    except Exception as e:
                        # Try simpler version
                        try:
                            self.driver.add_cookie({
                                "name": cookie.get("name"),
                                "value": cookie.get("value")
                            })
                        except:
                            pass
                
                print_colored_text(f"Loaded {len(cookies)} cookies from {self.cookies_file}", "green")
                return
            except Exception as e:
                print_colored_text(f"Error loading cookies file: {e}", "yellow")
        
        # Fallback to single _U cookie
        if self.cookie_value:
            cookie = {
                "name": "_U",
                "value": self.cookie_value,
                "domain": ".bing.com",
                "path": "/",
                "secure": True,
            }
            try:
                self.driver.add_cookie(cookie)
            except Exception as e:
                simple_cookie = {"name": "_U", "value": self.cookie_value}
                self.driver.add_cookie(simple_cookie)
    
    def dismiss_login_popup(self):
        """Dismiss the login popup if it appears."""
        try:
            # Wait a bit for popup to appear
            time.sleep(2)
            # Try to find and close the popup
            close_buttons = self.driver.find_elements(By.CSS_SELECTOR, "button.close, .modal-close, [aria-label='Close'], svg[data-icon='close']")
            for btn in close_buttons:
                try:
                    btn.click()
                    time.sleep(0.5)
                    return True
                except:
                    pass
            
            # Try clicking outside the popup
            try:
                overlay = self.driver.find_element(By.CSS_SELECTOR, ".modal-overlay, .overlay")
                overlay.click()
            except:
                pass
        except:
            pass
        return False
    
    def select_options(self):
        """Select model and aspect ratio options on the web page."""
        try:
            # Select Model
            if self.model in self.MODEL_SELECTORS:
                try:
                    # Click the model dropdown to open it
                    model_wrapper = self.driver.find_element(By.ID, "model_type_wrapper")
                    model_wrapper.click()
                    time.sleep(0.5)
                    
                    # Click the model option
                    model_selector = self.MODEL_SELECTORS[self.model]
                    model_btn = self.driver.find_element(By.CSS_SELECTOR, model_selector)
                    model_btn.click()
                    time.sleep(0.5)
                    print_colored_text(f"Selected model: {self.model}", "cyan")
                except Exception as e:
                    print_colored_text(f"Could not select model: {e}", "yellow")
            
            # Select Aspect Ratio
            if self.aspect_ratio in self.RATIO_SELECTORS:
                try:
                    # Click the aspect ratio dropdown to open it
                    ratio_wrapper = self.driver.find_element(By.ID, "aspect_ratio_wrapper")
                    ratio_wrapper.click()
                    time.sleep(0.5)
                    
                    # Click the ratio option
                    ratio_selector = self.RATIO_SELECTORS[self.aspect_ratio]
                    ratio_btn = self.driver.find_element(By.CSS_SELECTOR, ratio_selector)
                    ratio_btn.click()
                    time.sleep(0.5)
                    print_colored_text(f"Selected aspect ratio: {self.aspect_ratio}", "cyan")
                except Exception as e:
                    print_colored_text(f"Could not select aspect ratio: {e}", "yellow")
                    
        except Exception as e:
            print_colored_text(f"Error selecting options: {e}", "yellow")
    
    def upload_reference_image(self):
        """Upload a reference image for editing."""
        if not self.reference_image or not os.path.exists(self.reference_image):
            return False
        
        try:
            print_colored_text(f"Uploading reference image: {self.reference_image}", "cyan")
            abs_path = os.path.abspath(self.reference_image)
            
            # Click the upload button (paperclip icon) to trigger popups
            try:
                upload_btn = self.driver.find_element(By.CSS_SELECTOR, ".gm-ul__upload")
                upload_btn.click()
                time.sleep(1)
            except:
                print_colored_text("Upload button not found", "yellow")
                return False
            
            # Handle onboarding popup if it appears (first time use)
            try:
                continue_btn = WebDriverWait(self.driver, 2).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ".gi-consent .acf-button-standard__btn"))
                )
                continue_btn.click()
                time.sleep(0.5)
                print_colored_text("Dismissed onboarding popup", "cyan")
            except:
                # Try alternative selector
                try:
                    continue_btn = self.driver.find_element(By.CSS_SELECTOR, ".acf-button-standard__btn")
                    continue_btn.click()
                    time.sleep(0.5)
                    print_colored_text("Dismissed onboarding popup", "cyan")
                except:
                    pass  # No popup, continue
            
            # Find the hidden file input and make it visible via JavaScript
            try:
                file_input = self.driver.find_element(By.CSS_SELECTOR, ".gm-ul input[type='file']")
                
                # Make the hidden input visible so we can interact with it
                self.driver.execute_script("""
                    arguments[0].style.display = 'block';
                    arguments[0].style.visibility = 'visible';
                    arguments[0].style.opacity = '1';
                    arguments[0].style.width = '100px';
                    arguments[0].style.height = '50px';
                """, file_input)
                
                time.sleep(0.5)
                
                # Send the file path
                file_input.send_keys(abs_path)
                time.sleep(3)  # Wait for upload to complete
                print_colored_text("Image uploaded successfully!", "green")
                return True
                
            except Exception as e:
                print_colored_text(f"Could not upload image: {e}", "yellow")
                return False
                    
        except Exception as e:
            print_colored_text(f"Error uploading reference image: {e}", "yellow")
            return False
    
    def enter_prompt(self, prompt):
        """Enter a prompt in the Image Creator input field."""
        # Wait for the Image Creator input field (NOT the regular search box)
        try:
            # Use the correct selector for Bing Image Creator
            search_box = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "gi_form_q"))
            )
            search_box.clear()
            limited_prompt = prompt[:480]  # Limit prompt to 480 characters
            search_box.send_keys(limited_prompt)
            time.sleep(2)
            
            # Click the Create button instead of pressing Enter
            create_btn = self.driver.find_element(By.ID, "create_btn_c")
            create_btn.click()
            time.sleep(2)
        except Exception as e:
            print_colored_text(f"Error entering prompt: {e}", "red")
            # Fallback: try with Keys.RETURN
            search_box = self.driver.find_element(By.ID, "gi_form_q")
            search_box.send_keys(Keys.RETURN)
            time.sleep(1)
    
    def wait_for_loader(self):
        """Wait for the image generation to complete."""
        time.sleep(3)
        try:
            # Check if the prompt has been blocked
            if self.driver.find_elements(By.CLASS_NAME, "block_icon"):
                error_mt_elements = self.driver.find_elements(By.CLASS_NAME, "gil_err_mt")
                error_sbt_elements = self.driver.find_elements(By.CLASS_NAME, "gil_err_sbt1")
                if error_mt_elements:
                    print_colored_text(f"Error: {error_mt_elements[0].text}", "red")
                if error_sbt_elements:
                    print_colored_text(f"Details: {error_sbt_elements[0].text}", "yellow")
                return False
            
            # Default wait time - increase for GPT-4o and reference image editing
            time_to_wait_seconds = 30
            if self.model == "GPT-4o" or self.reference_image:
                time_to_wait_seconds = 120  # Longer wait for image editing
                print_colored_text("Using extended wait time (120s) for image editing...", "cyan")
            
            wait = WebDriverWait(self.driver, time_to_wait_seconds)
            wait.until(EC.presence_of_element_located((By.ID, "giloader")))
            
            # Check if boosts have run out
            reward_element = self.driver.find_element(By.ID, "reward_c")
            data_tb_value = reward_element.get_attribute("data-tb")
            if data_tb_value == "0":
                time.sleep(1)
                wait_time_elements = self.driver.find_elements(By.ID, "gi_rmtime")
                if wait_time_elements:
                    wait_time_text = wait_time_elements[0].text
                    wait_time_words = wait_time_text.split()
                    value = int(wait_time_words[0])
                    unit = wait_time_words[1]
                    if unit == "min":
                        time_to_wait_seconds += value * 60
                    elif unit == "sec":
                        time_to_wait_seconds += value
                else:
                    time_to_wait_seconds += 60
            
            # Wait until loader is hidden
            wait = WebDriverWait(self.driver, time_to_wait_seconds)
            print_colored_text(f"Waiting {time_to_wait_seconds} seconds for generation...", "cyan")
            wait.until(EC.invisibility_of_element_located((By.ID, "giloader")))
            
            # For DALL-E 3, wait until all 4 images are generated
            if self.model == "DALL-E 3":
                print_colored_text("Waiting for all 4 images to be generated...", "cyan")
                max_attempts = 30  # Max 30 seconds additional wait
                for attempt in range(max_attempts):
                    image_elements = self.driver.find_elements(By.CSS_SELECTOR, ".giric img.mimg")
                    if not image_elements:
                        image_elements = self.driver.find_elements(By.CSS_SELECTOR, ".img_cont .mimg")
                    
                    if len(image_elements) >= 4:
                        print_colored_text(f"All 4 images ready!", "green")
                        break
                    else:
                        print_colored_text(f"Found {len(image_elements)}/4 images, waiting...", "yellow")
                        time.sleep(1)
            
            # Extra wait for image to fully render (important for GPT-4o)
            if self.model == "GPT-4o" or self.reference_image:
                print_colored_text("Waiting 15s for image to fully render...", "cyan")
                time.sleep(15)  # Extra 15 seconds for full render
            else:
                time.sleep(3)
            
            return True
        except Exception as e:
            print_colored_text(f"Error: {e}", "red")
            return False
    
    def get_image_urls(self):
        """Extract image URLs without downloading. Returns list of (url, prompt) tuples."""
        try:
            # Updated selector: .giric contains the generated images
            image_elements = self.driver.find_elements(By.CSS_SELECTOR, ".giric img.mimg")
            
            if not image_elements:
                # Fallback to old selector
                image_elements = self.driver.find_elements(By.CSS_SELECTOR, ".img_cont .mimg")
            
            if not image_elements:
                print_colored_text("No images found!", "yellow")
                return []
            
            urls = []
            for element in image_elements:
                url = element.get_attribute("src")
                if url:
                    urls.append({
                        'url': url,
                        'prompt': self.current_prompt,
                        'model': self.model,
                        'ratio': self.aspect_ratio
                    })
            
            print_colored_text(f"Found {len(urls)} image URLs", "cyan")
            return urls
            
        except Exception as e:
            print_colored_text(f"Error getting URLs: {e}", "red")
            return []
    
    def download_images(self):
        """Download the generated images."""
        try:
            # Updated selector: .giric contains the generated images
            image_elements = self.driver.find_elements(By.CSS_SELECTOR, ".giric img.mimg")
            
            if not image_elements:
                # Fallback to old selector
                image_elements = self.driver.find_elements(By.CSS_SELECTOR, ".img_cont .mimg")
            
            if not image_elements:
                print_colored_text("No images found to download!", "yellow")
                return
                
            image_urls = [element.get_attribute("src") for element in image_elements]
            print_colored_text(f"Found {len(image_urls)} images to download", "cyan")
            
            # Create timestamp-based subfolder for this prompt
            timestamp = datetime.now().strftime("%d-%m-%Y (%H-%M)")
            prompt_short = sanitize_filename(self.current_prompt[:50])
            prompt_folder = os.path.join(self.save_folder, f"{timestamp}_{prompt_short}")
            os.makedirs(prompt_folder, exist_ok=True)
            self.last_output_folder = prompt_folder  # Store for GUI access
            
            random_string = generate_random_string()
            downloaded_count = 0
            
            for idx, (url, element) in enumerate(zip(image_urls, image_elements), 1):
                if not url:
                    continue
                    
                # Use index to make each filename unique
                file_path = os.path.join(prompt_folder, f"image_{idx}_{random_string}.jpg")
                
                try:
                    # Handle base64 data URLs
                    if url.startswith('data:image'):
                        # Extract base64 data: data:image/webp;base64,XXXXX
                        try:
                            header, data = url.split(',', 1)
                            image_data = base64.b64decode(data)
                            with open(file_path, "wb") as f:
                                f.write(image_data)
                            print_colored_text(f'Image {idx} saved (base64): "{file_path}"', 'blue')
                        except Exception as e:
                            print_colored_text(f"Error decoding base64 image: {e}", "yellow")
                            continue
                    else:
                        # Regular HTTP URL
                        parsed_url = urlparse(url)
                        new_url = urlunparse((
                            parsed_url.scheme,
                            parsed_url.netloc,
                            parsed_url.path,
                            parsed_url.params,
                            "",
                            "",
                        ))
                        new_url += "?pid=ImgGn"
                        
                        # Download image
                        response = requests.get(new_url, timeout=30)
                        with open(file_path, "wb") as f:
                            f.write(response.content)
                        print_colored_text(f'Image {idx} saved: "{file_path}"', 'blue')
                    
                    self._add_description_to_image(file_path, self.current_prompt)
                    downloaded_count += 1
                    
                except Exception as e:
                    print_colored_text(f"Error downloading image {idx}: {e}", "yellow")
                    continue
            
            # Save prompt to text file in the same folder
            prompt_file_path = os.path.join(prompt_folder, "prompt.txt")
            with open(prompt_file_path, "w", encoding="utf-8") as prompt_file:
                prompt_file.write(self.current_prompt)
            print_colored_text(f'Prompt saved: "{prompt_file_path}"', 'green')
            
            print_colored_text(f"Downloaded {downloaded_count}/{len(image_urls)} images to: {prompt_folder}", "green")
            
        except Exception as e:
            print_colored_text(f"Error downloading images: {e}", "red")
    
    def _add_description_to_image(self, file_path, description):
        """Add description to image EXIF data."""
        try:
            img = PILImage.open(file_path)
            if "exif" in img.info:
                exif_dict = piexif.load(img.info["exif"])
            else:
                exif_dict = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
            
            # Convert description to bytes
            exif_dict['0th'][piexif.ImageIFD.ImageDescription] = description.encode('utf-8')
            exif_bytes = piexif.dump(exif_dict)
            img.save(file_path, exif=exif_bytes)
            img.close()
        except Exception as e:
            # Silently ignore EXIF errors
            pass
    
    def refresh_and_recheck(self, timeout=10):
        """Refresh and recheck for images."""
        print_colored_text("Refreshing and rechecking...", "yellow")
        self.driver.refresh()
        time.sleep(3)
        try:
            WebDriverWait(self.driver, timeout).until_not(
                EC.presence_of_element_located((By.CSS_SELECTOR, '#girrcc > div:first-child.girr_blocked'))
            )
        except Exception:
            return False
        try:
            WebDriverWait(self.driver, timeout).until_not(
                EC.presence_of_element_located((By.CSS_SELECTOR, '#girrcc .girr_set.seled[data-imgcount="0"]'))
            )
            return True
        except Exception:
            return False
    
    def run(self):
        """Run the image generation process."""
        try:
            self._init_driver()
            
            for i, prompt in enumerate(self.prompts, 1):
                print_colored_text(f"\n{'='*50}", "cyan")
                print_colored_text(f"Prompt {i}/{len(self.prompts)}: {prompt}", "magenta")
                print_colored_text(f"{'='*50}", "cyan")
                
                # Navigate and set cookie
                self.navigate_to_bing_create_page()
                time.sleep(2)  # Wait for page to load
                
                # Set cookie and refresh to apply it
                self.set_cookie()
                self.driver.refresh()
                time.sleep(3)  # Wait for page to reload with cookie
                
                # Try to dismiss login popup if it appears
                self.dismiss_login_popup()
                
                # Select model and aspect ratio on the web
                self.select_options()
                
                # Upload reference image if provided (for editing)
                if self.reference_image:
                    self.upload_reference_image()
                
                self.current_prompt = prompt
                self.enter_prompt(self.current_prompt)
                
                if self.wait_for_loader():
                    self.download_images()
                else:
                    if self.refresh_and_recheck():
                        self.download_images()
                    else:
                        print_colored_text(f"Failed to generate images for prompt: {prompt}", "red")
            
            self.driver.quit()
            print_colored_text("\nAll prompts processed!", "green")
            
        except Exception as e:
            print_colored_text(f"Error: {e}", "red")
            if self.driver:
                self.driver.quit()
