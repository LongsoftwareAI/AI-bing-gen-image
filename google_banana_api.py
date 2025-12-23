"""
Google Banana Image Generator
Simplified approach using browser automation with API response capture.

Captures base64 images directly from API responses instead of downloading URLs.
Much faster and more reliable than URL-based downloads.

Usage:
    gen = GoogleBananaGenerator(cookies_file="flow_cookies.json")
    images = gen.generate("A cute cat sleeping")
"""

import os
import json
import time
import base64
import re
from datetime import datetime
from typing import Optional, List, Dict
from seleniumbase import Driver


class GoogleBananaGenerator:
    """
    Image generator using Google Banana (Flow/Whisk).
    Uses browser automation + API response capture for best reliability.
    
    Captures base64 images directly from the internal API response:
    - Endpoint: aisandbox-pa.googleapis.com/v1/projects/{id}/flowMedia:batchGenerateImages
    - Response contains base64-encoded JPEG in media[].image.generatedImage.encodedImage
    """
    
    FLOW_URL = "https://labs.google/fx/vi/tools/flow"
    
    # Model display names
    MODELS = {
        "nano-banana-pro": "Nano Banana Pro",
        "nano-banana": "Nano Banana", 
        "imagen-4": "Imagen 4"
    }
    
    # Aspect ratio display names
    RATIOS = {
        "16:9": "Khổ ngang (16:9)",
        "9:16": "Khổ dọc (9:16)",
        "1:1": "Vuông (1:1)"
    }
    
    def __init__(self,
                 cookies_file: str = "flow_cookies.json",
                 model: str = "nano-banana-pro",
                 aspect_ratio: str = "16:9",
                 image_count: int = 2,
                 save_folder: str = "output",
                 headless: bool = False):
        """
        Initialize generator.
        
        Args:
            cookies_file: Path to cookies JSON file
            model: nano-banana-pro, nano-banana, or imagen-4
            aspect_ratio: 16:9, 9:16, or 1:1
            image_count: Number of images (1-4)
            save_folder: Directory to save images
            headless: Run browser headlessly (not recommended)
        """
        self.cookies_file = cookies_file
        self.model = model
        self.aspect_ratio = aspect_ratio
        self.image_count = min(max(int(image_count), 1), 4)
        self.save_folder = save_folder
        self.headless = headless
        
        self.driver = None
        self.initialized = False
        
    def _init_browser(self):
        """Initialize browser with cookies."""
        if self.driver:
            return
            
        print("🌐 Starting browser...")
        self.driver = Driver(
            browser="chrome",
            headless=self.headless,
            uc=True,
            agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        self.driver.maximize_window()
        
        # Load cookies
        if os.path.exists(self.cookies_file):
            with open(self.cookies_file, 'r') as f:
                cookies = json.load(f)
            
            # First navigate to the domain to establish context
            print("   Loading domain context...")
            self.driver.get("https://labs.google")
            time.sleep(3)
            
            # Add cookies with proper handling
            added_count = 0
            skipped_count = 0
            
            for cookie in cookies:
                try:
                    name = cookie.get('name', '')
                    
                    # Skip __Host- cookies (cannot be set via JS)
                    if name.startswith('__Host-'):
                        skipped_count += 1
                        continue
                    
                    cookie_dict = {
                        'name': name,
                        'value': cookie.get('value', ''),
                        'path': cookie.get('path', '/'),
                    }
                    
                    # Handle domain
                    domain = cookie.get('domain', 'labs.google')
                    if domain.startswith('.'):
                        cookie_dict['domain'] = domain[1:]  # Remove leading dot
                    else:
                        cookie_dict['domain'] = domain
                    
                    # Handle secure flag for __Secure- cookies
                    if name.startswith('__Secure-') or cookie.get('secure', False):
                        cookie_dict['secure'] = True
                    
                    # Handle httpOnly if present
                    if cookie.get('httpOnly'):
                        cookie_dict['httpOnly'] = True
                    
                    # Handle sameSite
                    same_site = cookie.get('sameSite')
                    if same_site and same_site.lower() != 'null':
                        cookie_dict['sameSite'] = same_site.capitalize()
                    
                    self.driver.add_cookie(cookie_dict)
                    added_count += 1
                    
                except Exception as e:
                    skipped_count += 1
                    # Only print for important cookies
                    if 'session' in name.lower() or 'auth' in name.lower():
                        print(f"   ⚠️ Could not add {name}: {e}")
            
            print(f"✓ Cookies loaded: {added_count} added, {skipped_count} skipped")
            
            # IMPORTANT: Refresh page to apply cookies properly
            print("   Applying cookies...")
            self.driver.refresh()
            time.sleep(3)
            
            # Verify login by checking for session
            try:
                current_cookies = self.driver.get_cookies()
                session_cookies = [c for c in current_cookies if 'session' in c['name'].lower()]
                if session_cookies:
                    print(f"   ✓ Session active ({len(session_cookies)} session cookies)")
                else:
                    print("   ⚠️ No session cookies found - may need to re-login")
            except:
                pass
        else:
            print(f"   ⚠️ Cookie file not found: {self.cookies_file}")
    
    def _navigate_to_flow(self):
        """Navigate to Flow and prepare for generation."""
        print("📍 Opening Flow...")
        self.driver.get(self.FLOW_URL)
        time.sleep(3)
        
        # Inject interceptor EARLY before any API calls happen
        self._inject_interceptor()
        
        time.sleep(2)
        
        # Handle popup
        self._click_popup()
        
    def _click_popup(self):
        """Dismiss any popup dialogs."""
        try:
            for text in ['Tiếp tục', 'Continue', 'Accept', 'OK']:
                btns = self.driver.find_elements('xpath', f"//*[contains(text(), '{text}')]")
                for btn in btns:
                    if btn.is_displayed():
                        self.driver.execute_script("arguments[0].click();", btn)
                        time.sleep(1)
                        return
        except:
            pass
    
    def _setup_project(self):
        """Create new project and configure settings."""
        print("📁 Setting up project...")
        time.sleep(2)
        
        # Click "Dự án mới"
        try:
            btns = self.driver.find_elements('xpath', "//*[contains(text(), 'Dự án mới')]")
            for btn in btns:
                if btn.is_displayed():
                    self.driver.execute_script("arguments[0].click();", btn)
                    time.sleep(3)
                    break
        except:
            pass
        
        # Click "Images" tab
        try:
            tabs = self.driver.find_elements('css selector', 'button[role="radio"]')
            for tab in tabs:
                if 'image' in (tab.text or '').lower():
                    self.driver.execute_script("arguments[0].click();", tab)
                    time.sleep(0.5)
                    break
        except:
            pass
        
        # Open settings
        try:
            btns = self.driver.find_elements('css selector', 'button')
            for btn in btns:
                html = (btn.get_attribute('innerHTML') or '').lower()
                if 'tune' in html and btn.is_displayed():
                    self.driver.execute_script("arguments[0].click();", btn)
                    time.sleep(1)
                    break
        except:
            pass
        
        # Configure settings (model, ratio, count)
        self._configure_dropdown("model", self.MODELS.get(self.model, "Nano Banana Pro"))
        self._configure_dropdown("ratio", self.aspect_ratio)
        self._configure_count(self.image_count)
        
        # Close settings
        try:
            self.driver.execute_script("document.elementFromPoint(100, 300).click();")
            time.sleep(0.5)
        except:
            pass
        
        self.initialized = True
        print("✓ Project ready")
    
    def _configure_dropdown(self, dropdown_type: str, value: str):
        """Configure a dropdown setting."""
        try:
            dropdowns = self.driver.find_elements('css selector', 'button[role="combobox"]')
            for dd in dropdowns:
                text = (dd.text or '').lower()
                html = (dd.get_attribute('innerHTML') or '').lower()
                
                is_target = False
                if dropdown_type == "model":
                    is_target = any(m in text or m in html for m in ['imagen', 'banana', 'mô hình'])
                elif dropdown_type == "ratio":
                    is_target = any(r in text for r in ['16:9', '9:16', '1:1', 'khổ', 'khung'])
                
                if is_target and dd.is_displayed():
                    self.driver.execute_script("arguments[0].click();", dd)
                    time.sleep(0.5)
                    
                    options = self.driver.find_elements('css selector', '[role="option"]')
                    for opt in options:
                        if value.lower() in (opt.text or '').lower():
                            self.driver.execute_script("arguments[0].click();", opt)
                            time.sleep(0.3)
                            return True
                    
                    self.driver.execute_script("document.body.click();")
                    time.sleep(0.3)
        except:
            pass
        return False
    
    def _configure_count(self, count: int):
        """Configure output count."""
        print(f"   Setting output count to {count}...")
        try:
            dropdowns = self.driver.find_elements('css selector', 'button[role="combobox"]')
            for dd in dropdowns:
                text = (dd.text or '').strip()
                # Match patterns: "1", "2", "x2", "x4", etc
                if text in ['1', '2', '3', '4'] or text.startswith('x') or 'đầu ra' in text.lower():
                    # Check if it looks like a count dropdown (not model or ratio)
                    html = (dd.get_attribute('innerHTML') or '').lower()
                    if 'banana' in html or 'imagen' in html or 'khổ' in html or 'ratio' in html:
                        continue
                    
                    self.driver.execute_script("arguments[0].click();", dd)
                    time.sleep(0.5)
                    
                    options = self.driver.find_elements('css selector', '[role="option"]')
                    for opt in options:
                        opt_text = (opt.text or '').strip()
                        # Match "4", "x4", etc
                        if opt_text == str(count) or opt_text == f'x{count}' or opt_text == f'{count}':
                            self.driver.execute_script("arguments[0].click();", opt)
                            print(f"   ✓ Output count set to {count}")
                            time.sleep(0.3)
                            return True
                    
                    # Close dropdown if not found
                    self.driver.execute_script("document.body.click();")
                    time.sleep(0.2)
        except Exception as e:
            print(f"   ⚠️ Could not set count: {e}")
        
        print(f"   ⚠️ Could not find count dropdown, trying alternative method...")
        # Alternative: look for any dropdown with small numbers
        try:
            all_btns = self.driver.find_elements('css selector', 'button')
            for btn in all_btns:
                text = (btn.text or '').strip()
                aria = btn.get_attribute('aria-haspopup') or ''
                if text in ['1', '2', '3', '4', 'x1', 'x2', 'x3', 'x4'] and ('listbox' in aria or 'menu' in aria):
                    self.driver.execute_script("arguments[0].click();", btn)
                    time.sleep(0.5)
                    
                    options = self.driver.find_elements('css selector', '[role="option"], [role="menuitem"]')
                    for opt in options:
                        opt_text = (opt.text or '').strip()
                        if str(count) in opt_text:
                            self.driver.execute_script("arguments[0].click();", opt)
                            print(f"   ✓ Output count set to {count} (alt)")
                            time.sleep(0.3)
                            return True
        except:
            pass
        
        return False
    
    def _inject_interceptor(self):
        """Inject JavaScript to intercept API responses."""
        js = """
        window._capturedImages = [];
        window._capturedErrors = [];
        
        // Intercept fetch
        const origFetch = window.fetch;
        window.fetch = async function(...args) {
            const response = await origFetch.apply(this, args);
            const url = args[0];
            
            if (url.includes('batchGenerateImages') || url.includes('generateImage')) {
                try {
                    const clone = response.clone();
                    const data = await clone.json();
                    
                    if (data.media) {
                        data.media.forEach(m => {
                            if (m.image && m.image.generatedImage && m.image.generatedImage.encodedImage) {
                                window._capturedImages.push(m.image.generatedImage.encodedImage);
                            }
                        });
                    }
                    
                    if (data.error) {
                        window._capturedErrors.push(data.error);
                    }
                } catch(e) {
                    window._capturedErrors.push(e.message);
                }
            }
            
            return response;
        };
        
        return 'Interceptor ready';
        """
        self.driver.execute_script(js)
    
    def _get_captured_images(self) -> List[str]:
        """Get captured base64 images."""
        try:
            return self.driver.execute_script("return window._capturedImages || [];")
        except:
            return []
    
    def _clear_captured(self):
        """Clear captured images for next generation."""
        try:
            self.driver.execute_script("window._capturedImages = []; window._capturedErrors = [];")
        except:
            pass
    
    def generate(self, prompt: str) -> List[str]:
        """
        Generate images from prompt.
        
        Args:
            prompt: Text description for image generation
            
        Returns:
            List of saved image file paths
        """
        print(f"\n{'='*60}")
        print(f"🎨 GENERATING")
        print(f"   Prompt: {prompt[:50]}...")
        print(f"   Model: {self.model}")
        print(f"   Ratio: {self.aspect_ratio}")
        print(f"   Count: {self.image_count}")
        print("="*60)
        
        # Initialize if needed
        if not self.driver:
            self._init_browser()
            self._navigate_to_flow()
            self._setup_project()
        
        # Clear previous captures
        self._clear_captured()
        
        # Inject interceptor
        self._inject_interceptor()
        
        # Enter prompt
        try:
            textarea = self.driver.find_element('css selector', 'textarea')
            textarea.click()
            time.sleep(0.2)
            textarea.clear()
            textarea.send_keys(prompt)
            time.sleep(0.3)
        except Exception as e:
            print(f"❌ Could not enter prompt: {e}")
            return []
        
        # Click generate
        try:
            btns = self.driver.find_elements('css selector', 'button')
            clicked = False
            for btn in btns:
                if not btn.is_enabled() or not btn.is_displayed():
                    continue
                html = (btn.get_attribute('innerHTML') or '').lower()
                if 'arrow_forward' in html:
                    self.driver.execute_script("arguments[0].click();", btn)
                    clicked = True
                    print("✓ Generation started")
                    break
            
            if not clicked:
                # Fallback: find button with "Tạo" text
                for btn in btns:
                    if 'tạo' in (btn.text or '').lower() and btn.is_enabled():
                        self.driver.execute_script("arguments[0].click();", btn)
                        print("✓ Generation started (Tạo)")
                        clicked = True
                        break
            
            if not clicked:
                print("❌ Could not find generate button")
                return []
                
        except Exception as e:
            print(f"❌ Could not click generate: {e}")
            return []
        
        # Wait for generation and capture
        print("   Waiting for images...")
        last_count = 0
        stable_count = 0
        
        for i in range(90):  # Max 3 minutes
            time.sleep(2)
            
            # Check captured images
            captured = self._get_captured_images()
            current_count = len(captured) if captured else 0
            
            # Check if count stabilized (same for 2 iterations = generation done)
            if current_count > 0:
                if current_count == last_count:
                    stable_count += 1
                    if stable_count >= 2:
                        print(f"✓ Captured {current_count} images!")
                        return self._save_images(captured, prompt)
                else:
                    stable_count = 0
                last_count = current_count
            
            # If we have enough, return immediately
            if current_count >= self.image_count:
                print(f"✓ Captured {current_count} images!")
                return self._save_images(captured, prompt)
            
            # Progress indication
            if i % 5 == 0:
                try:
                    progress = self.driver.find_elements('xpath', "//*[contains(text(), '%')]")
                    for p in progress:
                        if p.is_displayed() and '%' in p.text:
                            print(f"   {p.text}")
                            break
                except:
                    pass
            
            # Check for errors
            try:
                errors = self.driver.execute_script("return window._capturedErrors || [];")
                if errors:
                    print(f"⚠️ API errors: {errors}")
            except:
                pass
        
        # Final check - save whatever we have
        captured = self._get_captured_images()
        if captured:
            print(f"⚠️ Timeout but got {len(captured)} images")
            return self._save_images(captured, prompt)
        
        # FALLBACK: Try to download from visible images
        print("   Trying fallback: downloading visible images...")
        try:
            images = self.driver.find_elements('css selector', 'img[src*="googleusercontent"]')
            visible_urls = []
            for img in images:
                if img.is_displayed():
                    src = img.get_attribute('src')
                    if src and 'googleusercontent' in src:
                        visible_urls.append(src)
            
            if visible_urls:
                print(f"   Found {len(visible_urls)} visible images")
                return self._download_images_from_urls(visible_urls, prompt)
        except Exception as e:
            print(f"   Fallback failed: {e}")
        
        print("⚠️ Timeout - no images captured or found")
        return []
    
    def _download_images_from_urls(self, urls: List[str], prompt: str) -> List[str]:
        """Download images from URLs (fallback method)."""
        import requests
        
        timestamp = datetime.now().strftime("%H%M%S")
        safe_prompt = "".join(c for c in prompt[:30] if c.isalnum() or c in (' ', '-', '_')).strip()
        folder = os.path.join(self.save_folder, f"{timestamp}_{safe_prompt}")
        os.makedirs(folder, exist_ok=True)
        
        # Get cookies from browser
        cookies = {}
        try:
            for c in self.driver.get_cookies():
                cookies[c['name']] = c['value']
        except:
            pass
        
        saved = []
        for i, url in enumerate(urls[:self.image_count]):
            try:
                response = requests.get(url, cookies=cookies, timeout=30)
                if response.status_code == 200 and len(response.content) > 10000:
                    filepath = os.path.join(folder, f"image_{i+1}.png")
                    with open(filepath, 'wb') as f:
                        f.write(response.content)
                    saved.append(filepath)
                    print(f"   ✓ Downloaded image_{i+1}.png ({len(response.content)//1024}KB)")
            except Exception as e:
                print(f"   ✗ Failed to download image {i+1}: {e}")
        
        # Save prompt
        if saved:
            with open(os.path.join(folder, "prompt.txt"), 'w', encoding='utf-8') as f:
                f.write(prompt)
            print(f"✓ Saved {len(saved)} images via fallback to {folder}")
        
        return saved
    
    def _save_images(self, images: List[str], prompt: str) -> List[str]:
        """Save base64 images to disk."""
        timestamp = datetime.now().strftime("%H%M%S")
        safe_prompt = "".join(c for c in prompt[:30] if c.isalnum() or c in (' ', '-', '_')).strip()
        folder = os.path.join(self.save_folder, f"{timestamp}_{safe_prompt}")
        os.makedirs(folder, exist_ok=True)
        
        saved = []
        for i, b64 in enumerate(images):
            try:
                # Handle data URL prefix
                if ',' in b64:
                    b64 = b64.split(',', 1)[1]
                
                img_data = base64.b64decode(b64)
                filepath = os.path.join(folder, f"image_{i+1}.jpg")
                
                with open(filepath, 'wb') as f:
                    f.write(img_data)
                
                saved.append(filepath)
                print(f"   ✓ image_{i+1}.jpg ({len(img_data)//1024}KB)")
                
            except Exception as e:
                print(f"   ✗ image_{i+1}: {e}")
        
        # Save prompt
        with open(os.path.join(folder, "prompt.txt"), 'w', encoding='utf-8') as f:
            f.write(prompt)
        
        print(f"✓ Saved to: {folder}")
        return saved
    
    def generate_batch(self, prompts: List[str]) -> Dict[str, List[str]]:
        """Generate images for multiple prompts."""
        results = {}
        
        for i, prompt in enumerate(prompts, 1):
            print(f"\n[{i}/{len(prompts)}]")
            results[prompt] = self.generate(prompt)
            
            if i < len(prompts):
                # Refresh for clean state
                print("🔄 Preparing next...")
                self.driver.refresh()
                time.sleep(3)
                self._click_popup()
                self._setup_project()
        
        return results
    
    def close(self):
        """Close browser."""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None
            self.initialized = False
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()


# Simple function interface
def generate_image(prompt: str,
                   cookies_file: str = "flow_cookies.json",
                   model: str = "nano-banana-pro",
                   aspect_ratio: str = "16:9",
                   image_count: int = 2,
                   save_folder: str = "output") -> List[str]:
    """
    Generate images from a text prompt.
    
    Example:
        images = generate_image("A cute cat sleeping")
        print(f"Saved: {images}")
    """
    with GoogleBananaGenerator(
        cookies_file=cookies_file,
        model=model,
        aspect_ratio=aspect_ratio,
        image_count=image_count,
        save_folder=save_folder
    ) as gen:
        return gen.generate(prompt)


if __name__ == "__main__":
    # Test
    with GoogleBananaGenerator(
        cookies_file="flow_cookies.json",
        model="nano-banana-pro",
        aspect_ratio="16:9",
        image_count=2,
        save_folder="output/test"
    ) as gen:
        result = gen.generate("A cute pig wearing a tiny hat")
        print(f"\n✅ Generated: {len(result)} images")
        for path in result:
            print(f"   {path}")
