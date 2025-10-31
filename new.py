from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import time

# Function to initialize the WebDriver
def initialize_driver():
    # Set up Chrome options (optional: run in headless mode)
    chrome_options = webdriver.ChromeOptions()
    # Uncomment the line below to run in headless mode
    # chrome_options.add_argument("--headless")
    
    # Initialize the WebDriver with ChromeDriver
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    return driver

# Function to scroll the Instagram feed
def auto_scroll(driver, scroll_pause_time=1):
    # Get the initial height of the page
    last_height = driver.execute_script("return document.body.scrollHeight")

    while True:
        # Scroll down to the bottom
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        
        # Wait to load the page
        time.sleep(scroll_pause_time)

        # Calculate new scroll height and compare with last scroll height
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

# Main function
def main():
    # Initialize the WebDriver
    driver = initialize_driver()

    try:
        # Open Instagram
        driver.get("https://www.instagram.com/")

        # Wait for the user to log in manually (you can automate login if needed)
        print("Please log in manually to Instagram...")
        input("Press Enter once you have logged in.")

        # Navigate to the Explore page (or any other section)
        driver.get("https://www.instagram.com/explore/")

        # Start auto-scrolling
        print("Starting auto-scrolling...")
        auto_scroll(driver)

    except Exception as e:
        print(f"An error occurred: {e}")

    finally:
        # Close the browser
        driver.quit()

if __name__ == "__main__":
    main()