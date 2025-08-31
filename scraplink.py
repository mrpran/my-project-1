
import os
import time
import requests
import shutil
from selenium import webdriver
from selenium.webdriver.common.by import By
from urllib.parse import urljoin

# Setup download folder
download_dir = os.path.abspath("upgb_circulars1")
os.makedirs(download_dir, exist_ok=True)

# Configure Chrome options
options = webdriver.ChromeOptions()
prefs = {
    "download.prompt_for_download": False,
    "plugins.always_open_pdf_externally": True
}
options.add_experimental_option("prefs", prefs)
options.add_experimental_option("detach", True)

# Launch driver
driver = webdriver.Chrome(options=options)
driver.get("https://upgbank.com/branch-admin/")
driver.maximize_window()

# Login manually
driver.find_element(By.ID, "username").send_keys("116736")
driver.find_element(By.ID, "password").send_keys("pran@123")
input("🔐 Solve CAPTCHA and login manually, then press ENTER once dashboard with circulars is visible...")

# Step 1: Get all pagination pages
driver.get("https://upgbank.com/branch-admin/base/")
time.sleep(2)
page_links = driver.find_elements(By.CSS_SELECTOR, ".pagination a")
page_numbers = sorted(set([int(a.text.strip()) for a in page_links if a.text.strip().isdigit()]))

# Step 2: Copy cookies to requests
cookies = {c['name']: c['value'] for c in driver.get_cookies()}
session = requests.Session()
for name, value in cookies.items():
    session.cookies.set(name, value)

# Step 3: Loop through all pages
with open("links.txt", "w", encoding="utf-8") as link_log:
    for page in page_numbers:
        url = f"https://upgbank.com/branch-admin/base/index.php?page={page}"
        driver.get(url)
        print(f"\n📄 Scraping Page {page} - {url}")
        time.sleep(2)

        rows = driver.find_elements(By.XPATH, "//table[contains(@class, 'table-bordered')]/tbody/tr")
        if not rows:
            print("⚠️ No rows found on this page.")
            continue

        for row in rows:
            try:
                cells = row.find_elements(By.TAG_NAME, "td")
                sno = cells[0].text.strip()
                title = cells[1].text.strip()
                download_link_tag = cells[6].find_element(By.CLASS_NAME, "addWatermark")
                aria_link = download_link_tag.get_attribute("aria-link")
                full_url = urljoin(driver.current_url, aria_link)

                # Log to links.txt
                link_log.write(full_url + "\n")
            except Exception as e:
                print("❌ Error in row:", e)

driver.quit()
