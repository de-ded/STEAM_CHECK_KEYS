#!/usr/bin/env python3
"""
Python3 Bulk Steam Key Importer with Manual Login
Uses Selenium for browser authentication and requests for API calls

Requirements: 
pip install requests selenium webdriver-manager
"""

import requests
import json
import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service


class SteamKeyImporter:
    def __init__(self):
        self.session = requests.Session()
        self.cookies = None
        self.session_id = None
        self.keys_file = "keys.txt"
        self.processed_keys = set()  # Для отслеживания уже обработанных ключей
        
    def setup_browser(self):
        """Configure Chrome browser for Steam login"""
        print("Setting up browser...")
        
        chrome_options = Options()
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--start-maximized")
        
        # Uncomment for headless mode (no browser window)
        # chrome_options.add_argument("--headless")
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # Mask automation detection
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return driver

    def manual_login(self):
        """Manual login via browser and extract cookies"""
        print("=" * 60)
        print("STEAM MANUAL LOGIN")
        print("=" * 60)
        print("1. A Chrome browser will open with Steam login page")
        print("2. Please complete the login process manually")
        print("3. After successful login, the browser will close automatically")
        print("4. Cookies will be saved for key redemption")
        print("\nMake sure you complete any CAPTCHA or 2FA in the browser")
        print("=" * 60)
        
        input("Press Enter to open browser...")
        
        driver = self.setup_browser()
        
        try:
            # Open Steam login page
            driver.get("https://store.steampowered.com/login/")
            print("Browser opened. Please log in to Steam...")
            
            # Wait for login to complete (detect successful redirect)
            wait = WebDriverWait(driver, 300)  # 5 minute timeout
            
            # Wait until we're no longer on login page
            def login_completed(driver):
                current_url = driver.current_url
                return "login" not in current_url and "steampowered.com" in current_url
            
            wait.until(login_completed)
            print("✓ Login detected as successful!")
            
            # Wait a bit more for all cookies to be set
            time.sleep(3)
            
            # Get all cookies
            self.cookies = driver.get_cookies()
            
            # Convert cookies to requests format
            cookie_dict = {}
            for cookie in self.cookies:
                cookie_dict[cookie['name']] = cookie['value']
                if cookie['name'] == 'sessionid':
                    self.session_id = cookie['value']
            
            # Set cookies in session
            self.session.cookies.update(cookie_dict)
            
            # Verify we have session ID
            if not self.session_id:
                print("Warning: No sessionid cookie found!")
            
            print(f"✓ Retrieved {len(self.cookies)} cookies")
            print(f"✓ Session ID: {self.session_id}")
            
            # Save cookies to file for future use
            self.save_cookies()
            
            return True
            
        except Exception as e:
            print(f"✗ Login failed: {e}")
            return False
        finally:
            driver.quit()
            print("Browser closed.")

    def save_cookies(self):
        """Save cookies to file for future sessions"""
        try:
            with open('steam_cookies.json', 'w') as f:
                json.dump(self.cookies, f, indent=2)
            print("✓ Cookies saved to steam_cookies.json")
        except Exception as e:
            print(f"✗ Failed to save cookies: {e}")

    def load_cookies(self):
        """Load cookies from file if available"""
        try:
            if os.path.exists('steam_cookies.json'):
                with open('steam_cookies.json', 'r') as f:
                    self.cookies = json.load(f)
                
                # Convert to requests format
                cookie_dict = {}
                for cookie in self.cookies:
                    cookie_dict[cookie['name']] = cookie['value']
                    if cookie['name'] == 'sessionid':
                        self.session_id = cookie['value']
                
                self.session.cookies.update(cookie_dict)
                print("✓ Cookies loaded from file")
                return True
        except Exception as e:
            print(f"✗ Failed to load cookies: {e}")
        return False

    def verify_login(self):
        """Verify that cookies are still valid"""
        try:
            response = self.session.get('https://store.steampowered.com/account/')
            return 'account' in response.url and response.status_code == 200
        except:
            return False

    def load_keys(self):
        """Load keys from file"""
        if not os.path.exists(self.keys_file):
            print(f"✗ File {self.keys_file} not found!")
            print("Create a keys.txt file with one key per line:")
            print("XXXXX-XXXXX-XXXXX")
            print("YYYYY-YYYYY-YYYYY")
            return None
            
        try:
            with open(self.keys_file, 'r', encoding='utf-8') as f:
                keys = [line.strip() for line in f if line.strip() and not line.startswith('#')]
                
            if not keys:
                print("✗ No valid keys found in the file")
                return None
                
            print(f"✓ Loaded {len(keys)} keys from {self.keys_file}")
            return keys
            
        except Exception as e:
            print(f"✗ Error reading keys file: {e}")
            return None

    def remove_key_from_file(self, key_to_remove):
        """Remove invalid key from keys.txt file"""
        try:
            if not os.path.exists(self.keys_file):
                return False
                
            with open(self.keys_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Фильтруем ключи, убирая тот который нужно удалить
            new_lines = []
            removed = False
            for line in lines:
                if line.strip() == key_to_remove:
                    removed = True
                    continue
                new_lines.append(line)
            
            if removed:
                with open(self.keys_file, 'w', encoding='utf-8') as f:
                    f.writelines(new_lines)
                print(f"✓ Removed invalid key from {self.keys_file}: {key_to_remove}")
                return True
            return False
            
        except Exception as e:
            print(f"✗ Error removing key from file: {e}")
            return False

    def redeem_key(self, key):
        """Redeem a single Steam key"""
        if not self.session_id:
            return {"success": False, "error": "NO_SESSION", "message": "No valid session"}
        
        try:
            response = self.session.post(
                'https://store.steampowered.com/account/ajaxregisterkey/',
                data={
                    'product_key': key,
                    'sessionid': self.session_id
                },
                headers={
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Referer': 'https://store.steampowered.com/account/registerkey',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            )
            
            response.raise_for_status()
            result = response.json()
            
            error_code = result.get("purchase_result_details")
            
            return {
                "success": result.get("success") == 1,
                "result": result,
                "error_code": error_code,
                "key": key
            }
            
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": "REQUEST_ERROR", "message": str(e), "key": key}
        except json.JSONDecodeError as e:
            return {"success": False, "error": "JSON_ERROR", "message": str(e), "key": key}
        except Exception as e:
            return {"success": False, "error": "UNKNOWN", "message": str(e), "key": key}

    def format_result(self, result):
        """Format redemption result for display"""
        if result["success"]:
            items = result["result"].get("purchase_receipt_info", {}).get("line_items", [])
            if items:
                item_names = [item.get("line_item_description", "Unknown") for item in items]
                return f"✓ SUCCESS: {result['key']} -> {', '.join(item_names)}"
            else:
                return f"✓ SUCCESS: {result['key']} -> Activated successfully"
        else:
            error_map = {
                9: "Already owned",
                13: "Not available in your region", 
                14: "Invalid key format",
                15: "Key already used",
                24: "Requires base game",
                36: "PS3 linkage required",
                50: "Wallet code (use redeemwalletcode)",
                53: "Too many activation attempts"
            }
            
            error_code = result.get("error_code", "UNKNOWN")
            error_msg = error_map.get(error_code, f"Error {error_code}")
            
            return f"✗ FAILED: {result['key']} -> {error_msg}"

    def handle_special_errors(self, result):
        """Handle special error cases like invalid keys and rate limiting"""
        error_code = result.get("error_code")
        
        # Код 14: Invalid key - удаляем из файла
        if error_code == 14:
            print("🔄 Removing invalid key from file...")
            self.remove_key_from_file(result["key"])
            return "REMOVED"
        
        # Код 53: Too many activation attempts - останавливаем работу
        elif error_code == 53:
            print("🚨 TOO MANY ACTIVATION ATTEMPTS DETECTED!")
            print("🚨 Steam has temporarily blocked activation requests.")
            print("🚨 Please wait several hours before trying again.")
            return "STOP"
        
        return "CONTINUE"

    def run(self):
        """Main execution function"""
        print("STEAM BULK KEY IMPORTER")
        print("=" * 60)
        
        # Try to load existing cookies first
        if self.load_cookies() and self.verify_login():
            print("✓ Using existing session")
        else:
            print("✗ No valid session found, starting manual login...")
            if not self.manual_login():
                print("Login failed. Exiting.")
                return
        
        # Verify login worked
        if not self.verify_login():
            print("✗ Login verification failed")
            return
        
        # Load keys
        keys = self.load_keys()
        if not keys:
            return
        
        print(f"\nStarting to process {len(keys)} keys...")
        print("=" * 60)
        
        successful = 0
        results = []
        should_stop = False
        
        for i, key in enumerate(keys, 1):
            if should_stop:
                print("Stopping execution due to rate limiting...")
                break
                
            if key in self.processed_keys:
                print(f"⏭️  Skipping already processed key: {key}")
                continue
                
            print(f"\n[{i}/{len(keys)}] Processing: {key}")
            
            result = self.redeem_key(key)
            results.append(result)
            self.processed_keys.add(key)
            
            # Display result
            formatted_result = self.format_result(result)
            print(formatted_result)
            
            if result["success"]:
                successful += 1
            else:
                # Обрабатываем специальные ошибки
                action = self.handle_special_errors(result)
                if action == "STOP":
                    should_stop = True
                    break
                elif action == "REMOVED":
                    # Ключ уже удален из файла, продолжаем
                    pass
            
            # Rate limiting delay (только если продолжаем работу)
            if not should_stop and i < len(keys):
                delay = 10  # 10 seconds between requests
                print(f"Waiting {delay} seconds...")
                time.sleep(delay)
        
        # Summary
        print("\n" + "=" * 60)
        print("PROCESSING SUMMARY")
        print("=" * 60)
        print(f"Total keys processed: {len(results)}")
        print(f"Successful: {successful}")
        print(f"Failed: {len(results) - successful}")
        
        if should_stop:
            print(f"⏸️  Processing stopped due to rate limiting")
            print(f"⏸️  Remaining keys: {len(keys) - len(results)}")
        
        # Save detailed results
        self.save_results(results, successful, should_stop)
        
        print(f"\nDetailed results saved to redemption_results.json")

    def save_results(self, results, successful_count, stopped_early):
        """Save detailed results to file"""
        output = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "summary": {
                "total_processed": len(results),
                "successful": successful_count,
                "failed": len(results) - successful_count,
                "stopped_early": stopped_early
            },
            "results": results
        }
        
        try:
            with open("redemption_results.json", "w", encoding='utf-8') as f:
                json.dump(output, f, indent=2, ensure_ascii=False)
            print("✓ Results saved successfully")
        except Exception as e:
            print(f"✗ Failed to save results: {e}")


def main():
    """Main function with error handling"""
    try:
        importer = SteamKeyImporter()
        importer.run()
    except KeyboardInterrupt:
        print("\n\nProcess interrupted by user")
    except Exception as e:
        print(f"\n\nFatal error: {e}")
        print("Please check your setup and try again")


if __name__ == "__main__":
    print("Steam Key Importer - Manual Login Version")
    print("Features: Auto-remove invalid keys, Stop on rate limiting")
    print("Requirements: Chrome browser must be installed")
    main()