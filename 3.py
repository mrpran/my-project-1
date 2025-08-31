from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager
from urllib.parse import urljoin
import os
import time
import shutil
import re

# Config
USERNAME = "116736"
PASSWORD = "pran@123"
START_URL = "https://upgbank.com/branch-admin/"
BASE_URL = "https://upgbank.com/branch-admin/base/"
DOWNLOAD_DIR = os.path.join(os.getcwd(), "upgb_circulars_v7")
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Setup Chrome
options = webdriver.ChromeOptions()
prefs = {
    "download.default_directory": DOWNLOAD_DIR,
    "download.prompt_for_download": False,
    "download.directory_upgrade": True,
    "plugins.always_open_pdf_externally": True
}
options.add_experimental_option("prefs", prefs)
options.add_experimental_option("detach", True)

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
wait = WebDriverWait(driver, 20)

# Login
driver.get(START_URL)
driver.maximize_window()
time.sleep(2)
driver.find_element(By.ID, "username").send_keys(USERNAME)
driver.find_element(By.ID, "password").send_keys(PASSWORD)
print("🔐 Credentials filled. Solve CAPTCHA and Login manually.")
input("✅ Press Enter once you are logged in and circulars are visible...")

# Function to wait for a new PDF to finish downloading
def wait_for_new_pdf(before_files):
    timeout = 60
    while timeout > 0:
        current_files = set(os.listdir(DOWNLOAD_DIR))
        new_files = current_files - before_files
        pdfs = [f for f in new_files if f.endswith(".pdf")]
        partials = [f for f in new_files if f.endswith(".crdownload")]
        if pdfs and not partials:
            return pdfs[0]
        time.sleep(1)
        timeout -= 1
    return None

# Function to scrape one page
def scrape_page(page_number):
    if page_number == 1:
        driver.get(BASE_URL)
    else:
        driver.get(f"{BASE_URL}index.php?page={page_number}")
    print(f"📄 Scraping Page {page_number}...")

    try:
        wait.until(EC.presence_of_element_located((By.XPATH, "//table[contains(@class, 'table')]/tbody")))
        rows = driver.find_elements(By.XPATH, "//table[contains(@class, 'table')]/tbody/tr")
    except TimeoutException:
        print("⚠️ No rows found.")
        return False

    for row in rows:
        try:
            cols = row.find_elements(By.TAG_NAME, "td")
            sno = cols[0].text.strip()
            title = cols[1].text.strip()
            dept = cols[3].text.strip()

            # Clean department folder name
            safe_folder = re.sub(r'[<>:"/\\|?*]', '_', dept).strip()
            folder_path = os.path.join(DOWNLOAD_DIR, safe_folder)
            os.makedirs(folder_path, exist_ok=True)

            # Track files before download
            before_files = set(os.listdir(DOWNLOAD_DIR))

            # Trigger download
            link = cols[6].find_element(By.CLASS_NAME, "addWatermark")
            driver.execute_script("arguments[0].click();", link)

            # Wait for the new file
            downloaded_file = wait_for_new_pdf(before_files)
            if downloaded_file:
                src_path = os.path.join(DOWNLOAD_DIR, downloaded_file)
                safe_title = re.sub(r'[<>:"/\\|?*]', '_', title).strip()
                clean_name = f"{sno} - {safe_title}.pdf"
                dest_path = os.path.join(folder_path, clean_name)
                shutil.move(src_path, dest_path)
                print(f"✅ Saved: {clean_name}")
            else:
                print(f"❌ No PDF detected after clicking: {title}")

        except Exception as e:
            print("❌ Error in row:", e)

    return True

# Scrape all pages
page = 1
while True:
    success = scrape_page(page)
    if not success:
        break
    page += 1

driver.quit()
print("✅ All circulars scraped and saved.")
