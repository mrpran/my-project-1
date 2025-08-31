import os
import time
import json
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from urllib.parse import urljoin

# Setup download/output folder
# Path of the folder where the running script is located
base_dir = os.path.dirname(os.path.abspath(__file__))

# JSON file path in the same folder
json_output_path = os.path.join(base_dir, "upgb_circulars.json")

# Configure Chrome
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

# Step 1: Go to circulars table
driver.get("https://upgbank.com/branch-admin/base/")
time.sleep(2)

# Step 2: Get all pagination pages
page_links = driver.find_elements(By.CSS_SELECTOR, ".pagination a")
page_numbers = sorted(set([int(a.text.strip()) for a in page_links if a.text.strip().isdigit()]))

if not page_numbers:
    page_numbers = [1]  # fallback for single-page

# Step 3: Copy cookies to requests session
cookies = {c['name']: c['value'] for c in driver.get_cookies()}
session = requests.Session()
for name, value in cookies.items():
    session.cookies.set(name, value)

# Step 4: Scrape circulars
all_circulars = []
seen_links = set()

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
            if len(cells) < 7:
                continue

            title = cells[1].text.strip()
            code = cells[2].text.strip()
            department = cells[3].text.strip()
            year = cells[4].text.strip()

            link_element = cells[6].find_element(By.CLASS_NAME, "addWatermark")
            aria_link = link_element.get_attribute("aria-link")
            if not aria_link:
                continue

            aria_link = aria_link.replace("&amp;", "&")
            full_url = urljoin(driver.current_url, aria_link)

            if full_url in seen_links:
                continue
            seen_links.add(full_url)

            circular = {
                "title": title,
                "code": code,
                "department": department,
                "year": year,
                "full_link": full_url
            }
            all_circulars.append(circular)

        except Exception as e:
            print("❌ Error parsing a row:", e)

# Step 5: Save to JSON
with open(json_output_path, "w", encoding="utf-8") as f:
    json.dump(all_circulars, f, ensure_ascii=False, indent=2)

print(f"\n✅ Saved {len(all_circulars)} circulars to: {json_output_path}")

driver.quit()
