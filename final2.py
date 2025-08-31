import os
import time
import json
import re
from urllib.parse import urljoin

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager

# ------------------------
# Setup Chrome
# ------------------------
options = webdriver.ChromeOptions()
options.add_experimental_option("detach", True)

prefs = {
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "plugins.always_open_pdf_externally": True,
}
options.add_experimental_option("prefs", prefs)

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
driver.get("https://upgbank.com/branch-admin/")
driver.maximize_window()

# ------------------------
# Autofill credentials
# ------------------------
time.sleep(2)
driver.find_element(By.ID, "username").send_keys("116736")
driver.find_element(By.ID, "password").send_keys("pran@123")
print("🔐 Username and password entered. Please solve CAPTCHA and click Login.")
input("✅ Press Enter after successful login and when circulars table is visible...")

# ------------------------
# Wait for circulars table
# ------------------------
try:
    WebDriverWait(driver, 30).until(
        EC.presence_of_element_located((By.XPATH, "//table[contains(@class, 'table-bordered')]"))
    )
    print("✅ Circulars table loaded.")
except TimeoutException:
    print("❌ Circulars table not found. Exiting.")
    driver.quit()
    exit()

# ------------------------
# Setup download folder
# ------------------------
script_dir = os.path.dirname(os.path.abspath(__file__))
json_path = os.path.join(script_dir, "upgb_circulars.json")
download_folder = os.path.join(script_dir, "demo")
os.makedirs(download_folder, exist_ok=True)

# Enable Chrome downloads to our folder
driver.execute_cdp_cmd(
    "Page.setDownloadBehavior",
    {
        "behavior": "allow",
        "downloadPath": download_folder
    }
)

# ------------------------
# Read links from JSON
# ------------------------
with open(json_path, "r", encoding="utf-8") as f:
    circulars = json.load(f)

# Filter only items with full_link and title
items = [item for item in circulars if "full_link" in item and "title" in item and "code" in item]
print(f"📄 Found {len(items)} circulars with links, titles, and codes.")

# ------------------------
# Helper to sanitize filename
# ------------------------
def safe_filename(text):
    text = text.strip().replace("/", "-").replace("\\", "-")
    text = re.sub(r'[<>:"/\\|?*]', '', text)
    text = re.sub(r"\s+", " ", text)
    return text[:180]  # limit length to avoid OS errors

# ------------------------
# Wait for download to complete
# ------------------------
def wait_for_download(prev_files, timeout=120):
    start_time = time.time()
    while time.time() - start_time < timeout:
        current_files = os.listdir(download_folder)
        new_files = [f for f in current_files if f not in prev_files and f.lower().endswith(".pdf")]
        if new_files and not any(f.endswith(".crdownload") for f in current_files):
            return new_files[0]
        time.sleep(0.5)
    raise TimeoutException("Download did not complete in time.")

# ------------------------
# Download loop
# ------------------------
for idx, item in enumerate(items, start=1):
    full_url = item["full_link"]
    title = item["title"]
    code = str(item["code"]).strip()

    combined_name = f"{code} - {title}"
    safe_title = safe_filename(combined_name) + ".pdf"

    # Skip if already downloaded
    if os.path.exists(os.path.join(download_folder, safe_title)):
        print(f"[{idx}] 🟡 Already downloaded: {safe_title}")
        continue

    full_url = urljoin("https://upgbank.com/branch-admin/", full_url) if not full_url.startswith("http") else full_url
    print(f"[{idx}] ⬇️ Downloading: {safe_title}")

    before_files = os.listdir(download_folder)

    try:
        driver.get(full_url)
        time.sleep(2)
        downloaded_file = wait_for_download(before_files)
        downloaded_path = os.path.join(download_folder, downloaded_file)
        renamed_path = os.path.join(download_folder, safe_title)

        os.rename(downloaded_path, renamed_path)
        print(f"[{idx}] ✅ Saved as: {safe_title}")

    except Exception as e:
        print(f"[{idx}] ❌ Failed: {e}")
