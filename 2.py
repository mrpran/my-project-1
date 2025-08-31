
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from urllib.parse import urljoin
import os
import requests
import shutil
import time

# Setup Chrome
options = webdriver.ChromeOptions()
options.add_experimental_option("detach", True)

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
driver.get("https://upgbank.com/branch-admin/")
driver.maximize_window()

# Autofill credentials
time.sleep(2)
driver.find_element(By.ID, "username").send_keys("116736")
driver.find_element(By.ID, "password").send_keys("pran@123")
print("🔐 Username and password entered. Please solve CAPTCHA and click Login.")
input("✅ Press Enter after successful login and when circulars table is visible...")

# Wait for circulars table to appear directly (no URL check)
try:
    WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.XPATH, "//table[contains(@class, 'table-bordered')]"))
    )
    print("✅ Circulars table loaded.")
except TimeoutException:
    print("❌ Circulars table not found. Exiting.")
    driver.quit()
    exit()

# Create download folder
download_dir = "upgb_circulars"
os.makedirs(download_dir, exist_ok=True)

# Setup requests session
session = requests.Session()
for cookie in driver.get_cookies():
    session.cookies.set(cookie['name'], cookie['value'])

page = 1
while True:
    print(f"📥 Scraping Page {page}...")
    time.sleep(2)

    try:
        rows = driver.find_elements(By.XPATH, "//table[contains(@class, 'table-bordered')]/tbody/tr")
        if not rows:
            print("⚠️ No rows found.")
            break

        for row in rows:
            try:
                cells = row.find_elements(By.TAG_NAME, "td")
                sno = cells[0].text.strip()
                title = cells[1].text.strip()
                download_link_tag = cells[6].find_element(By.CLASS_NAME, "addWatermark")
                aria_link = download_link_tag.get_attribute("aria-link")
                full_url = urljoin(driver.current_url, aria_link)
                filename = f"{sno}_{title[:50].replace(' ', '_').replace('/', '-')}.pdf"
                filepath = os.path.join(download_dir, filename)

                response = session.get(full_url, stream=True)
                if response.status_code == 200:
                    with open(filepath, 'wb') as f:
                        shutil.copyfileobj(response.raw, f)
                    print(f"✅ Downloaded: {filename}")
                else:
                    print(f"❌ Failed: {full_url}")
            except Exception as e:
                print("❌ Error in row:", e)

        # Try to go to next page
        try:
            next_btn = driver.find_element(By.LINK_TEXT, "Next")
            if "disabled" in next_btn.get_attribute("class"):
                print("✅ End of pagination.")
                break
            else:
                next_btn.click()
                page += 1
        except NoSuchElementException:
            print("✅ No 'Next' button found.")
            break

    except Exception as e:
        print("❌ Error scraping:", e)
        break

driver.quit()
