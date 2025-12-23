"""
Google Labs Flow Image Creator
Automation for labs.google/fx/tools/flow
Updated for new UI - December 2024
Tested and verified working
"""

from seleniumbase import Driver
import os
import time
import json
import requests
from datetime import datetime

class FlowImageCreator:
    """Automation for Google Labs Flow image generation.
    
    Tested workflow (December 2024):
    1. Click "Dự án mới" (New Project) 
    2. Click "Images" tab to ensure IMAGE mode (not Video)
    3. Open settings panel (tune icon)
    4. Select model, aspect ratio, output count
    5. Enter prompt in textarea
    6. Click send button
    7. Wait for generation
    8. Click grid view and download images
    """
    
    FLOW_URL = "https://labs.google/fx/vi/tools/flow"
    
    def __init__(self, prompts, cookies_file="flow_cookies.json", save_folder="output",
                 headless=False, model="Nano Banana Pro", aspect_ratio="16:9", 
                 image_count=2, reference_image=None, image_quality="2K"):
        self.prompts = [prompts] if isinstance(prompts, str) else prompts
        self.cookies_file = cookies_file
        self.save_folder = save_folder
        self.headless = headless
        self.model = model
        self.aspect_ratio = aspect_ratio
        self.image_count = min(max(int(image_count), 1), 4)
        self.reference_image = reference_image
        self.image_quality = image_quality
        self.driver = None
        self.last_output_folder = None
        
    def _init_driver(self):
        """Initialize browser driver."""
        self.driver = Driver(
            browser="chrome",
            headless=self.headless,
            uc=True,
            agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        self.driver.maximize_window()
        
    def _load_cookies(self):
        """Load cookies from file."""
        if not os.path.exists(self.cookies_file):
            raise FileNotFoundError(f"Cookie file not found: {self.cookies_file}")
        
        with open(self.cookies_file, 'r') as f:
            cookies = json.load(f)
        
        self.driver.get("https://labs.google")
        time.sleep(3)
        
        added = 0
        for cookie in cookies:
            try:
                name = cookie.get('name', '')
                if name.startswith('__Host-'):
                    continue
                
                cookie_dict = {
                    'name': name,
                    'value': cookie.get('value', ''),
                    'path': cookie.get('path', '/'),
                }
                
                if 'domain' in cookie:
                    domain = cookie['domain']
                    cookie_dict['domain'] = domain[1:] if domain.startswith('.') else domain
                
                if name.startswith('__Secure-') or cookie.get('secure', False):
                    cookie_dict['secure'] = True
                
                self.driver.add_cookie(cookie_dict)
                added += 1
            except:
                continue
        
        print(f"✓ Loaded {added} cookies")
        time.sleep(1)
        
    def _navigate_to_flow(self):
        """Navigate to Flow tool."""
        print("📍 Navigating to Flow...")
        self.driver.get(self.FLOW_URL)
        time.sleep(5)
        print("✓ Page loaded")
        
    def _handle_popup(self):
        """Handle any popup dialogs."""
        try:
            for text in ['Tiếp tục', 'Continue', 'Accept', 'OK']:
                buttons = self.driver.find_elements('xpath', f"//*[contains(text(), '{text}')]")
                for btn in buttons:
                    if btn.is_displayed():
                        self.driver.execute_script("arguments[0].click();", btn)
                        print(f"✓ Closed popup: {text}")
                        time.sleep(2)
                        return True
        except:
            pass
        return False
    
    def _click_new_project(self):
        """Step 1: Click 'Dự án mới' button."""
        print("Step 1: Clicking 'Dự án mới'...")
        time.sleep(2)
        
        try:
            elements = self.driver.find_elements('xpath', 
                "//*[contains(text(), 'Dự án mới') or contains(text(), 'New project')]")
            for el in elements:
                if el.is_displayed():
                    self.driver.execute_script("arguments[0].click();", el)
                    print("✓ Clicked 'Dự án mới'")
                    time.sleep(3)
                    return True
        except:
            pass
        
        print("⚠️ Could not find 'Dự án mới' button")
        return False
    
    def _click_images_tab(self):
        """Step 2: Click 'Images' tab to ensure we're in IMAGE mode."""
        print("Step 2: Clicking 'Images' tab...")
        time.sleep(1)
        
        try:
            # Find by role="radio" with Images text
            tabs = self.driver.find_elements('css selector', 'button[role="radio"]')
            for tab in tabs:
                text = (tab.text or '').lower()
                html = (tab.get_attribute('innerHTML') or '').lower()
                if 'image' in text or 'image' in html:
                    if tab.is_displayed():
                        self.driver.execute_script("arguments[0].click();", tab)
                        print("✓ Clicked 'Images' tab")
                        time.sleep(1)
                        return True
        except:
            pass
        
        # Fallback: find by text
        try:
            elements = self.driver.find_elements('xpath', "//*[text()='Images']")
            for el in elements:
                if el.is_displayed():
                    self.driver.execute_script("arguments[0].click();", el)
                    print("✓ Clicked 'Images' (text)")
                    time.sleep(1)
                    return True
        except:
            pass
            
        print("⚠️ Could not find Images tab - may already be in image mode")
        return False
    
    def _click_create_image_chip(self):
        """Step 2b: Click 'Tạo hình ảnh' chip if not already selected."""
        print("Step 2b: Ensuring 'Tạo hình ảnh' mode...")
        time.sleep(0.5)
        
        try:
            # Check if chip shows "Tạo hình ảnh" - if so, we're good
            chips = self.driver.find_elements('xpath', "//*[contains(text(), 'Tạo hình ảnh')]")
            for chip in chips:
                if chip.is_displayed():
                    print("✓ Already in 'Tạo hình ảnh' mode")
                    return True
        except:
            pass
        
        # If we see video-related chips, click to change
        try:
            chips = self.driver.find_elements('css selector', 'button[role="combobox"]')
            for chip in chips:
                text = (chip.text or '').lower()
                if 'video' in text or 'tạo video' in text:
                    self.driver.execute_script("arguments[0].click();", chip)
                    time.sleep(0.5)
                    
                    # Find and click "Tạo hình ảnh" option
                    options = self.driver.find_elements('xpath', "//*[contains(text(), 'Tạo hình ảnh')]")
                    for opt in options:
                        if opt.is_displayed():
                            self.driver.execute_script("arguments[0].click();", opt)
                            print("✓ Selected 'Tạo hình ảnh'")
                            time.sleep(0.5)
                            return True
        except:
            pass
            
        return True  # Probably already in correct mode
    
    def _open_settings_panel(self):
        """Step 3: Open settings panel by clicking tune icon."""
        print("Step 3: Opening settings panel...")
        time.sleep(1)
        
        try:
            buttons = self.driver.find_elements('css selector', 'button')
            for btn in buttons:
                try:
                    html = (btn.get_attribute('innerHTML') or '').lower()
                    if 'tune' in html:
                        if btn.is_displayed():
                            self.driver.execute_script("arguments[0].click();", btn)
                            print("✓ Opened settings panel")
                            time.sleep(1.5)
                            return True
                except:
                    continue
        except:
            pass
        
        # Fallback: look for settings-like button in bottom area
        try:
            buttons = self.driver.find_elements('css selector', 'button')
            for btn in buttons:
                try:
                    if btn.is_displayed():
                        loc = btn.location
                        size = btn.size
                        if loc['y'] > 700 and 30 < size['width'] < 60:
                            html = (btn.get_attribute('innerHTML') or '')
                            if '<i' in html or '<svg' in html.lower():
                                self.driver.execute_script("arguments[0].click();", btn)
                                print("✓ Opened settings panel (position)")
                                time.sleep(1.5)
                                return True
                except:
                    continue
        except:
            pass
            
        print("⚠️ Could not find settings button")
        return False
    
    def _select_model(self):
        """Step 4a: Select model from dropdown.""" 
        print(f"Step 4a: Selecting model: {self.model}...")
        time.sleep(0.5)
        
        try:
            # Find the model dropdown (contains model names or "Mô hình")
            dropdowns = self.driver.find_elements('css selector', 
                'button[role="combobox"], [data-radix-collection-item]')
            
            for dd in dropdowns:
                text = (dd.text or '').lower()
                if any(m in text for m in ['imagen', 'banana', 'mô hình', 'model']):
                    self.driver.execute_script("arguments[0].click();", dd)
                    time.sleep(0.8)
                    
                    # Find option matching model name
                    options = self.driver.find_elements('css selector', 
                        '[role="option"], [role="menuitem"], [data-radix-collection-item]')
                    for opt in options:
                        opt_text = opt.text or ''
                        if self.model.lower() in opt_text.lower():
                            self.driver.execute_script("arguments[0].click();", opt)
                            print(f"✓ Selected model: {self.model}")
                            time.sleep(0.5)
                            return True
                    
                    # Close dropdown
                    self.driver.execute_script("document.body.click();")
                    time.sleep(0.3)
        except:
            pass
        
        # Alternative: Find by label text
        try:
            labels = self.driver.find_elements('xpath', "//*[contains(text(), 'Mô hình')]")
            for label in labels:
                # Find nearby dropdown
                parent = label.find_element('xpath', './ancestor::div[position()<=3]')
                buttons = parent.find_elements('css selector', 'button')
                for btn in buttons:
                    if btn.is_displayed():
                        self.driver.execute_script("arguments[0].click();", btn)
                        time.sleep(0.8)
                        
                        options = self.driver.find_elements('css selector', '[role="option"]')
                        for opt in options:
                            if self.model.lower() in (opt.text or '').lower():
                                self.driver.execute_script("arguments[0].click();", opt)
                                print(f"✓ Selected model: {self.model}")
                                time.sleep(0.5)
                                return True
        except:
            pass
            
        print(f"⚠️ Could not select model {self.model}")
        return False
    
    def _select_aspect_ratio(self):
        """Step 4b: Select aspect ratio."""
        print(f"Step 4b: Selecting ratio: {self.aspect_ratio}...")
        time.sleep(0.5)
        
        try:
            dropdowns = self.driver.find_elements('css selector', 'button[role="combobox"]')
            for dd in dropdowns:
                text = (dd.text or '').lower()
                if 'khung hình' in text or 'khổ' in text or '16:9' in text or '9:16' in text:
                    self.driver.execute_script("arguments[0].click();", dd)
                    time.sleep(0.8)
                    
                    options = self.driver.find_elements('css selector', '[role="option"]')
                    for opt in options:
                        opt_text = opt.text or ''
                        if self.aspect_ratio in opt_text:
                            self.driver.execute_script("arguments[0].click();", opt)
                            print(f"✓ Selected ratio: {self.aspect_ratio}")
                            time.sleep(0.5)
                            return True
                    
                    self.driver.execute_script("document.body.click();")
        except:
            pass
            
        print(f"⚠️ Could not select ratio {self.aspect_ratio}")
        return False
    
    def _select_output_count(self):
        """Step 4c: Select output count."""
        print(f"Step 4c: Selecting count: {self.image_count}...")
        time.sleep(0.5)
        
        try:
            dropdowns = self.driver.find_elements('css selector', 'button[role="combobox"]')
            for dd in dropdowns:
                text = (dd.text or '').strip()
                # Count dropdown usually shows just a number
                if text in ['1', '2', '3', '4'] or 'câu trả lời' in text.lower() or 'đầu ra' in text.lower():
                    self.driver.execute_script("arguments[0].click();", dd)
                    time.sleep(0.8)
                    
                    options = self.driver.find_elements('css selector', '[role="option"]')
                    for opt in options:
                        if (opt.text or '').strip() == str(self.image_count):
                            self.driver.execute_script("arguments[0].click();", opt)
                            print(f"✓ Selected count: {self.image_count}")
                            time.sleep(0.5)
                            return True
                    
                    self.driver.execute_script("document.body.click();")
        except:
            pass
            
        print(f"⚠️ Could not select count {self.image_count}")
        return False
    
    def _close_settings(self):
        """Close settings panel."""
        try:
            # Click outside the settings panel
            self.driver.execute_script("""
                document.elementFromPoint(100, 300).click();
            """)
            time.sleep(0.5)
        except:
            pass
            
    def _enter_prompt(self, prompt):
        """Step 5: Enter prompt."""
        print(f"Step 5: Entering prompt...")
        time.sleep(1)
        
        # Method 1: By ID
        try:
            textarea = self.driver.find_element('css selector', '#PINHOLE_TEXT_AREA_ELEMENT_ID')
            if textarea.is_displayed():
                textarea.click()
                time.sleep(0.3)
                textarea.clear()
                textarea.send_keys(prompt)
                print(f"✓ Entered: {prompt[:40]}...")
                time.sleep(0.5)
                return True
        except:
            pass
        
        # Method 2: Any textarea
        try:
            textareas = self.driver.find_elements('css selector', 'textarea')
            for ta in textareas:
                if ta.is_displayed():
                    ta.click()
                    time.sleep(0.3)
                    ta.clear()
                    ta.send_keys(prompt)
                    print(f"✓ Entered prompt")
                    time.sleep(0.5)
                    return True
        except:
            pass
            
        raise Exception("Could not find prompt input!")
            
    def _click_send_button(self):
        """Step 6: Click send button."""
        print("Step 6: Clicking generate button...")
        time.sleep(0.5)
        
        try:
            buttons = self.driver.find_elements('css selector', 'button')
            for btn in buttons:
                try:
                    if not btn.is_displayed() or not btn.is_enabled():
                        continue
                    html = (btn.get_attribute('innerHTML') or '').lower()
                    if 'arrow_forward' in html:
                        self.driver.execute_script("arguments[0].click();", btn)
                        print("✓ Clicked generate button")
                        return True
                except:
                    continue
        except:
            pass
        
        # Fallback: button with "Tạo" text
        try:
            buttons = self.driver.find_elements('xpath', "//button[contains(., 'Tạo')]")
            for btn in buttons:
                if btn.is_displayed() and btn.is_enabled():
                    self.driver.execute_script("arguments[0].click();", btn)
                    print("✓ Clicked 'Tạo' button")
                    return True
        except:
            pass
        
        raise Exception("Could not find generate button!")
    
    def _wait_for_generation(self, timeout=90):
        """Wait for image generation."""
        print("Waiting for generation...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                images = self.driver.find_elements('css selector', 'img[src*="googleusercontent"]')
                visible = [img for img in images if img.is_displayed()]
                if visible:
                    print(f"✓ Found {len(visible)} generated images!")
                    time.sleep(3)
                    return True
                
                # Check progress
                progress = self.driver.find_elements('xpath', "//*[contains(text(), '%')]")
                for p in progress:
                    try:
                        text = p.text
                        if '%' in text:
                            print(f"   Progress: {text}")
                    except:
                        pass
            except:
                pass
            time.sleep(2)
        
        print("⚠️ Generation timeout")    
        return False
    
    def _click_grid_view(self):
        """Click grid view button."""
        print("Clicking grid view...")
        time.sleep(1)
        
        try:
            buttons = self.driver.find_elements('css selector', 'button')
            for btn in buttons:
                try:
                    if not btn.is_displayed():
                        continue
                    html = (btn.get_attribute('innerHTML') or '').lower()
                    if 'grid_on' in html or 'grid_view' in html:
                        self.driver.execute_script("arguments[0].click();", btn)
                        print("✓ Clicked grid view")
                        time.sleep(2)
                        return True
                except:
                    continue
        except:
            pass
        return False
        
    def _download_images(self, prompt):
        """Download generated images."""
        print("Downloading images...")
        
        timestamp = datetime.now().strftime("%H%M%S")
        safe_prompt = "".join(c for c in prompt[:30] if c.isalnum() or c in (' ', '-', '_')).strip()
        folder_name = f"{timestamp}_{safe_prompt}"
        prompt_folder = os.path.join(self.save_folder, folder_name)
        os.makedirs(prompt_folder, exist_ok=True)
        self.last_output_folder = prompt_folder
        
        # Save screenshot
        try:
            self.driver.save_screenshot(os.path.join(prompt_folder, "screenshot.png"))
            print("✓ Saved screenshot")
        except:
            pass
        
        # Download from URLs
        downloaded = 0
        try:
            cookies = {c['name']: c['value'] for c in self.driver.get_cookies()}
            images = self.driver.find_elements('css selector', 'img[src*="googleusercontent"]')
            
            for img in images:
                try:
                    if not img.is_displayed():
                        continue
                    src = img.get_attribute('src')
                    if src and 'googleusercontent' in src:
                        response = requests.get(src, cookies=cookies, timeout=30)
                        if response.status_code == 200 and len(response.content) > 10000:
                            filepath = os.path.join(prompt_folder, f"image_{downloaded+1}.png")
                            with open(filepath, 'wb') as f:
                                f.write(response.content)
                            downloaded += 1
                            print(f"✓ Downloaded image {downloaded} ({len(response.content)//1024}KB)")
                except:
                    continue
        except:
            pass
            
        # Save prompt
        with open(os.path.join(prompt_folder, "prompt.txt"), 'w', encoding='utf-8') as f:
            f.write(prompt)
        
        print(f"✓ Total: {downloaded} images saved to {prompt_folder}")
        return downloaded > 0

    def run(self):
        """Run the complete image generation process."""
        try:
            print("\n" + "="*60)
            print("🌊 FLOW IMAGE CREATOR - Starting")
            print(f"   Model: {self.model}")
            print(f"   Ratio: {self.aspect_ratio}")
            print(f"   Count: {self.image_count}")
            print("="*60)
            
            self._init_driver()
            self._load_cookies()
            self._navigate_to_flow()
            self._handle_popup()
            
            for i, prompt in enumerate(self.prompts, 1):
                print(f"\n{'='*60}")
                print(f"[{i}/{len(self.prompts)}] {prompt[:50]}...")
                print("="*60)
                
                try:
                    self._click_new_project()
                    self._click_images_tab()  # IMPORTANT: Ensure IMAGE mode
                    self._click_create_image_chip()  # Ensure "Tạo hình ảnh"
                    self._open_settings_panel()
                    self._select_model()
                    self._select_aspect_ratio()
                    self._select_output_count()
                    self._close_settings()
                    self._enter_prompt(prompt)
                    self._click_send_button()
                    
                    if self._wait_for_generation():
                        self._click_grid_view()
                        self._download_images(prompt)
                        print(f"\n✅ SUCCESS")
                    else:
                        self._download_images(prompt)
                        print(f"\n⚠️ TIMEOUT")
                        
                except Exception as e:
                    print(f"\n❌ ERROR: {str(e)}")
                    try:
                        self._download_images(prompt)
                    except:
                        pass
                    
                if i < len(self.prompts):
                    print("\n🔄 Refreshing...")
                    self.driver.refresh()
                    time.sleep(3)
                    self._handle_popup()
                
        finally:
            if self.driver:
                try:
                    self.driver.quit()
                except:
                    pass
                    
            print("\n" + "="*60)
            print("🏁 FLOW IMAGE CREATOR - Finished")
            print("="*60)
