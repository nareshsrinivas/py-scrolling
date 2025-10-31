#!/usr/bin/env python3
"""
Enhanced Instagram Reel Auto-Scroller with Mobile Support
Supports both web and mobile automation using Appium.

Features:
- Web automation (Selenium)
- Mobile automation (Appium)
- Smart reel detection
- Configuration management
- Logging and analytics
- Error recovery
"""

import time
import random
import json
import os
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

# Web automation imports
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

# Mobile automation imports (optional)
try:
    from appium import webdriver as appium_webdriver
    from appium.webdriver.common.appiumby import AppiumBy
    APPIUM_AVAILABLE = True
except ImportError:
    APPIUM_AVAILABLE = False
    print("📱 Appium not installed. Mobile automation unavailable.")

class PlatformType(Enum):
    WEB = "web"
    ANDROID = "android"
    IOS = "ios"

@dataclass
class ScrollerConfig:
    """Configuration for the Instagram Scroller"""
    platform: PlatformType = PlatformType.WEB
    headless: bool = False
    max_scrolls: int = 20
    delay_between_reels: float = 3.0
    min_delay: float = 1.0
    max_delay: float = 5.0
    timeout: int = 30
    user_data_dir: Optional[str] = None
    log_level: str = "INFO"
    save_analytics: bool = True

class AnalyticsTracker:
    """Track scrolling analytics and performance"""
    
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.total_scrolls = 0
        self.successful_scrolls = 0
        self.failed_scrolls = 0
        self.total_watch_time = 0.0
        self.average_reel_duration = 0.0
        self.scroll_times = []
        
    def start_session(self):
        self.start_time = datetime.now()
        
    def end_session(self):
        self.end_time = datetime.now()
        
    def log_scroll(self, success: bool, watch_time: float):
        self.total_scrolls += 1
        if success:
            self.successful_scrolls += 1
        else:
            self.failed_scrolls += 1
        self.total_watch_time += watch_time
        self.scroll_times.append(watch_time)
        
    def get_stats(self) -> Dict[str, Any]:
        duration = (self.end_time - self.start_time).total_seconds() if self.end_time else 0
        return {
            "session_duration": duration,
            "total_scrolls": self.total_scrolls,
            "successful_scrolls": self.successful_scrolls,
            "failed_scrolls": self.failed_scrolls,
            "success_rate": (self.successful_scrolls / max(self.total_scrolls, 1)) * 100,
            "total_watch_time": self.total_watch_time,
            "average_reel_duration": sum(self.scroll_times) / max(len(self.scroll_times), 1),
            "scrolls_per_minute": (self.total_scrolls / max(duration / 60, 1)) if duration > 0 else 0
        }

class EnhancedInstagramScroller:
    """Enhanced Instagram Reel Scroller with multiple platform support"""
    
    def __init__(self, config: ScrollerConfig):
        self.config = config
        self.driver = None
        self.wait = None
        self.is_logged_in = False
        self.analytics = AnalyticsTracker()
        self.setup_logging()
        
        if config.platform == PlatformType.WEB:
            self.setup_web_driver()
        elif config.platform in [PlatformType.ANDROID, PlatformType.IOS]:
            if APPIUM_AVAILABLE:
                self.setup_mobile_driver()
            else:
                raise RuntimeError("Appium not available for mobile automation")
    
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=getattr(logging, self.config.log_level),
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('instagram_scroller.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def setup_web_driver(self):
        """Setup Chrome WebDriver for web automation"""
        chrome_options = Options()
        
        # Anti-detection settings
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Mobile simulation for web
        mobile_emulation = {
            "deviceMetrics": {"width": 375, "height": 812, "pixelRatio": 3.0},
            "userAgent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1"
        }
        chrome_options.add_experimental_option("mobileEmulation", mobile_emulation)
        
        if self.config.user_data_dir:
            chrome_options.add_argument(f"--user-data-dir={self.config.user_data_dir}")
        
        if self.config.headless:
            chrome_options.add_argument("--headless")
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.wait = WebDriverWait(self.driver, self.config.timeout)
        
        self.logger.info("✅ Web driver initialized successfully")
    
    def setup_mobile_driver(self):
        """Setup Appium for mobile automation"""
        if self.config.platform == PlatformType.ANDROID:
            desired_caps = {
                'platformName': 'Android',
                'deviceName': 'Android Device',
                'appPackage': 'com.instagram.android',
                'appActivity': 'com.instagram.mainactivity.MainActivity',
                'automationName': 'UiAutomator2',
                'noReset': True
            }
        else:  # iOS
            desired_caps = {
                'platformName': 'iOS',
                'deviceName': 'iPhone',
                'bundleId': 'com.burbn.instagram',
                'automationName': 'XCUITest',
                'noReset': True
            }
        
        self.driver = appium_webdriver.Remote('http://localhost:4723/wd/hub', desired_caps)
        self.wait = WebDriverWait(self.driver, self.config.timeout)
        
        self.logger.info(f"✅ Mobile driver initialized for {self.config.platform.value}")
    
    def smart_wait(self, min_time: float = None, max_time: float = None):
        """Intelligent waiting with randomization"""
        min_time = min_time or self.config.min_delay
        max_time = max_time or self.config.max_delay
        delay = random.uniform(min_time, max_time)
        time.sleep(delay)
        return delay
    
    def login_web(self, username: str, password: str) -> bool:
        """Login to Instagram web version"""
        try:
            self.logger.info("🔐 Logging into Instagram (Web)...")
            self.driver.get("https://www.instagram.com/accounts/login/")
            
            self.smart_wait(2, 4)
            
            # Handle cookie banner
            try:
                accept_cookies = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Accept')]")
                accept_cookies.click()
                self.smart_wait(1, 2)
            except:
                pass
            
            # Fill login form
            username_input = self.wait.until(EC.presence_of_element_located((By.NAME, "username")))
            username_input.clear()
            username_input.send_keys(username)
            
            password_input = self.driver.find_element(By.NAME, "password")
            password_input.clear()
            password_input.send_keys(password)
            
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()
            
            self.smart_wait(3, 5)
            
            # Check login success
            if "instagram.com" in self.driver.current_url and "login" not in self.driver.current_url:
                self.is_logged_in = True
                self.logger.info("✅ Successfully logged in!")
                
                # Handle popups
                self.handle_post_login_popups()
                return True
            else:
                self.logger.error("❌ Login failed!")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Login error: {str(e)}")
            return False
    
    def handle_post_login_popups(self):
        """Handle various popups after login"""
        popups_to_handle = [
            "//button[contains(text(), 'Not Now')]",
            "//button[contains(text(), 'Not now')]",
            "//button[contains(text(), 'Cancel')]",
            "//button[contains(text(), 'Skip')]"
        ]
        
        for popup_xpath in popups_to_handle:
            try:
                popup_button = WebDriverWait(self.driver, 3).until(
                    EC.element_to_be_clickable((By.XPATH, popup_xpath))
                )
                popup_button.click()
                self.smart_wait(1, 2)
                self.logger.info(f"✅ Handled popup: {popup_xpath}")
            except TimeoutException:
                continue
    
    def navigate_to_reels_web(self) -> bool:
        """Navigate to Instagram Reels (Web)"""
        try:
            self.logger.info("📱 Navigating to Reels (Web)...")
            self.driver.get("https://www.instagram.com/reels/")
            self.smart_wait(3, 5)
            
            # Wait for reels to load
            self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "video")))
            self.logger.info("✅ Successfully navigated to Reels")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to navigate to reels: {str(e)}")
            return False
    
    def navigate_to_reels_mobile(self) -> bool:
        """Navigate to Instagram Reels (Mobile)"""
        try:
            self.logger.info("📱 Navigating to Reels (Mobile)...")
            
            if self.config.platform == PlatformType.ANDROID:
                # Find and tap reels tab
                reels_tab = self.wait.until(
                    EC.element_to_be_clickable((AppiumBy.XPATH, "//android.widget.ImageView[@content-desc='Reels']"))
                )
                reels_tab.click()
            else:  # iOS
                reels_tab = self.wait.until(
                    EC.element_to_be_clickable((AppiumBy.ACCESSIBILITY_ID, "Reels"))
                )
                reels_tab.click()
            
            self.smart_wait(2, 4)
            self.logger.info("✅ Successfully navigated to Reels")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to navigate to reels: {str(e)}")
            return False
    
    def get_video_info_web(self) -> Dict[str, Any]:
        """Get video information for web platform"""
        try:
            video_info = self.driver.execute_script("""
                const video = document.querySelector('video');
                if (video) {
                    return {
                        duration: video.duration || 15,
                        currentTime: video.currentTime || 0,
                        ended: video.ended || false,
                        paused: video.paused || false,
                        muted: video.muted || false
                    };
                }
                return {duration: 15, currentTime: 0, ended: false, paused: false, muted: false};
            """)
            return video_info
        except:
            return {"duration": 15, "currentTime": 0, "ended": False, "paused": False, "muted": False}
    
    def is_video_completed(self) -> bool:
        """Check if current video has completed"""
        if self.config.platform == PlatformType.WEB:
            video_info = self.get_video_info_web()
            return video_info["ended"] or (video_info["currentTime"] >= video_info["duration"] - 0.5)
        else:
            # For mobile, use time-based completion (simplified)
            return True  # Implement mobile-specific video detection logic here
    
    def scroll_to_next_reel_web(self):
        """Scroll to next reel on web platform"""
        try:
            self.logger.info("⬇️ Scrolling to next reel (Web)...")
            
            # Multiple scroll methods for better reliability
            scroll_methods = [
                # Method 1: Arrow key
                lambda: self.driver.find_element(By.TAG_NAME, "body").send_keys(Keys.ARROW_DOWN),
                
                # Method 2: JavaScript scroll
                lambda: self.driver.execute_script("window.scrollBy(0, window.innerHeight);"),
                
                # Method 3: Touch simulation
                lambda: self.driver.execute_script("""
                    const event = new TouchEvent('touchstart', {
                        touches: [{clientX: window.innerWidth/2, clientY: window.innerHeight/2}]
                    });
                    document.dispatchEvent(event);
                    setTimeout(() => {
                        const endEvent = new TouchEvent('touchend', {
                            touches: [{clientX: window.innerWidth/2, clientY: window.innerHeight/4}]
                        });
                        document.dispatchEvent(endEvent);
                    }, 100);
                """)
            ]
            
            # Try each method until one works
            for i, method in enumerate(scroll_methods):
                try:
                    method()
                    self.logger.info(f"✅ Scrolled using method {i+1}")
                    break
                except Exception as e:
                    self.logger.warning(f"⚠️ Scroll method {i+1} failed: {str(e)}")
                    if i == len(scroll_methods) - 1:
                        raise e
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Error scrolling: {str(e)}")
            return False
    
    def scroll_to_next_reel_mobile(self):
        """Scroll to next reel on mobile platform"""
        try:
            self.logger.info("⬇️ Scrolling to next reel (Mobile)...")
            
            if self.config.platform == PlatformType.ANDROID:
                # Swipe up gesture
                size = self.driver.get_window_size()
                start_x = size['width'] // 2
                start_y = size['height'] * 0.8
                end_x = size['width'] // 2
                end_y = size['height'] * 0.2
                
                self.driver.swipe(start_x, start_y, end_x, end_y, 800)
                
            else:  # iOS
                # iOS swipe gesture
                size = self.driver.get_window_size()
                self.driver.execute_script("mobile: swipe", {
                    "direction": "up",
                    "startX": size['width'] // 2,
                    "startY": size['height'] * 0.8,
                    "endX": size['width'] // 2,
                    "endY": size['height'] * 0.2
                })
            
            self.logger.info("✅ Mobile swipe completed")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Mobile scroll error: {str(e)}")
            return False
    
    def wait_for_reel_completion(self) -> float:
        """Wait for current reel to complete and return watch time"""
        start_time = time.time()
        
        if self.config.platform == PlatformType.WEB:
            video_info = self.get_video_info_web()
            duration = video_info["duration"]
            self.logger.info(f"📊 Reel duration: {duration:.1f}s")
            
            while time.time() - start_time < self.config.timeout:
                current_info = self.get_video_info_web()
                current_time = current_info["currentTime"]
                
                if self.is_video_completed():
                    watch_time = time.time() - start_time
                    self.logger.info(f"✅ Reel completed! Watch time: {watch_time:.1f}s")
                    return watch_time
                
                # Progress indicator
                progress = (current_time / duration) * 100 if duration > 0 else 0
                self.logger.info(f"📈 Progress: {progress:.1f}% ({current_time:.1f}/{duration:.1f}s)")
                
                time.sleep(0.5)
        else:
            # For mobile, use estimated watch time
            estimated_duration = random.uniform(10, 30)  # Typical reel duration
            self.logger.info(f"📊 Estimated mobile reel duration: {estimated_duration:.1f}s")
            time.sleep(estimated_duration)
        
        watch_time = time.time() - start_time
        self.logger.info(f"⏰ Timeout/completion reached. Watch time: {watch_time:.1f}s")
        return watch_time
    
    def start_auto_scroll(self):
        """Start the main auto-scrolling process"""
        if not self.is_logged_in and self.config.platform == PlatformType.WEB:
            self.logger.error("❌ Please login first!")
            return
        
        # Navigate to reels
        if self.config.platform == PlatformType.WEB:
            if not self.navigate_to_reels_web():
                return
        else:
            if not self.navigate_to_reels_mobile():
                return
        
        self.analytics.start_session()
        self.logger.info(f"🚀 Starting auto-scroll for {self.config.max_scrolls} reels on {self.config.platform.value}")
        
        try:
            for i in range(self.config.max_scrolls):
                self.logger.info(f"\n🎬 Processing Reel #{i+1}/{self.config.max_scrolls}")
                
                # Wait for reel completion
                watch_time = self.wait_for_reel_completion()
                
                # Scroll to next reel
                if self.config.platform == PlatformType.WEB:
                    scroll_success = self.scroll_to_next_reel_web()
                else:
                    scroll_success = self.scroll_to_next_reel_mobile()
                
                # Log analytics
                self.analytics.log_scroll(scroll_success, watch_time)
                
                # Wait between reels
                actual_delay = self.smart_wait(self.config.delay_between_reels)
                self.logger.info(f"⏳ Waited {actual_delay:.1f}s before next reel")
                
                if not scroll_success:
                    self.logger.warning("⚠️ Scroll failed, but continuing...")
            
            self.analytics.end_session()
            self.logger.info(f"\n🎉 Completed scrolling session!")
            self.print_analytics()
            
        except KeyboardInterrupt:
            self.analytics.end_session()
            self.logger.info(f"\n⏹️ Session stopped by user")
            self.print_analytics()
        except Exception as e:
            self.analytics.end_session()
            self.logger.error(f"\n❌ Error during auto-scroll: {str(e)}")
            self.print_analytics()
    
    def print_analytics(self):
        """Print session analytics"""
        stats = self.analytics.get_stats()
        self.logger.info("\n📊 Session Analytics:")
        self.logger.info("=" * 40)
        self.logger.info(f"Session Duration: {stats['session_duration']:.1f}s")
        self.logger.info(f"Total Scrolls: {stats['total_scrolls']}")
        self.logger.info(f"Successful Scrolls: {stats['successful_scrolls']}")
        self.logger.info(f"Success Rate: {stats['success_rate']:.1f}%")
        self.logger.info(f"Total Watch Time: {stats['total_watch_time']:.1f}s")
        self.logger.info(f"Average Reel Duration: {stats['average_reel_duration']:.1f}s")
        self.logger.info(f"Scrolls Per Minute: {stats['scrolls_per_minute']:.1f}")
        
        if self.config.save_analytics:
            self.save_analytics_to_file(stats)
    
    def save_analytics_to_file(self, stats: Dict[str, Any]):
        """Save analytics to JSON file"""
        try:
            filename = f"instagram_analytics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(filename, 'w') as f:
                json.dump(stats, f, indent=2)
            self.logger.info(f"📁 Analytics saved to {filename}")
        except Exception as e:
            self.logger.error(f"❌ Failed to save analytics: {str(e)}")
    
    def close(self):
        """Close the driver and cleanup"""
        if self.driver:
            self.driver.quit()
            self.logger.info("🔚 Driver closed successfully")

def create_config_from_user_input() -> ScrollerConfig:
    """Interactive configuration setup"""
    print("🎬 Instagram Reel Auto-Scroller Configuration")
    print("=" * 50)
    
    # Platform selection
    print("\nSelect Platform:")
    print("1. Web (Chrome browser)")
    if APPIUM_AVAILABLE:
        print("2. Android (via Appium)")
        print("3. iOS (via Appium)")
    
    while True:
        try:
            choice = input("\nEnter choice (1-3): ").strip()
            if choice == "1":
                platform = PlatformType.WEB
                break
            elif choice == "2" and APPIUM_AVAILABLE:
                platform = PlatformType.ANDROID
                break
            elif choice == "3" and APPIUM_AVAILABLE:
                platform = PlatformType.IOS
                break
            else:
                print("❌ Invalid choice. Please try again.")
        except KeyboardInterrupt:
            print("\n👋 Configuration cancelled")
            exit()
    
    # Basic settings
    max_scrolls = int(input("Number of reels to scroll (default 20): ") or "20")
    delay = float(input("Delay between reels in seconds (default 3.0): ") or "3.0")
    headless = input("Run in headless mode? (y/N): ").lower().startswith('y')
    
    return ScrollerConfig(
        platform=platform,
        max_scrolls=max_scrolls,
        delay_between_reels=delay,
        headless=headless,
        save_analytics=True
    )

def main():
    """Main function"""
    print("🎬 Enhanced Instagram Reel Auto-Scroller")
    print("=" * 50)
    
    try:
        # Get configuration
        config = create_config_from_user_input()
        
        # Initialize scroller
        scroller = EnhancedInstagramScroller(config)
        
        # Login for web platform
        if config.platform == PlatformType.WEB:
            print("\n🔐 Login Required")
            username = input("Instagram Username: ").strip()
            password = input("Instagram Password: ").strip()
            
            if not username or not password:
                print("❌ Username and password are required!")
                return
            
            if not scroller.login_web(username, password):
                print("❌ Login failed. Please check credentials.")
                return
        
        # Start scrolling
        scroller.start_auto_scroll()
        
    except KeyboardInterrupt:
        print("\n⏹️ Process interrupted by user")
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
    finally:
        try:
            scroller.close()
        except:
            pass

if __name__ == "__main__":
    main()