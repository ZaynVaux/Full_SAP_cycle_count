import time
import json
import os
import pyautogui
from selenium.webdriver.common.alert import Alert
from selenium.common.exceptions import StaleElementReferenceException
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import ElementNotInteractableException
import json
import os
from getpass import getpass
from cryptography.fernet import Fernet


#########################################
# Asks the user if they want to go through the full inventory or a certain spot (helps save time in program crashed unexpectedly )
#########################################
print("This program will run through all items in the physical stock list if no specific starting point is given.")

specific_start = input("Do you have a specific GP number you want to start from? (y/n): ").strip().lower()

start_value = None
if specific_start =="y":
    start_value = input("Enter GP number to start from : ").strip().upper()
    start_point = True
else:
    start_point = False

remove_rebuilt = input(
    "Do you have any GP id's that are rebuilt or a core? (y/n): "
).strip().lower()

rebuilt_gp_ids = []

if remove_rebuilt == "y":

    while True:
        gp_to_be_removed = input(
            "Enter a rebuilt GP id (or type 'done'): ").strip().upper()

        if gp_to_be_removed == "DONE":
            break

        rebuilt_gp_ids.append(gp_to_be_removed)

#asks user for email and password to log into SAP session
print("Login info is needed for the cycle count program to execute, note information entered is not stored anywhere and forgotten when the program is closed.")
username = input("Please enter email: ")
password = input("Please enter password: ")


#starts driver
sap ="https://prod.gpfiori.com"
driver = webdriver.Edge()
driver.maximize_window()
driver.get(sap)



#wait function instead of using time.sleep
wait = WebDriverWait(driver, 30)
actions = ActionChains(driver)

#needs login info due to using a web driver
username_box = wait.until(EC.visibility_of_element_located((By.NAME, "username")))
username_box.send_keys(username + Keys.ENTER)
password_box = wait.until(EC.visibility_of_element_located((By.ID, "password")))
password_box.send_keys(password + Keys.ENTER)

wait_condition =wait.until(EC.presence_of_element_located((By.XPATH, "//div[contains(@class,'sapUshellShell')]")))

#marks original window tab before the swap
original_window = driver.current_window_handle

# open new tab and wait for it
driver.execute_script("window.open('');")
wait.until(EC.number_of_windows_to_be(2))

# switch to the new tab
new_tab = [w for w in driver.window_handles if w != original_window][0]
driver.switch_to.window(new_tab)

# now navigates to WH monitor
driver.get("https://prod.gpfiori.com/sap/bc/ui2/flp#EWMWarehouse-monitor?sap-ui-tech-hint=GUI&sap-ie=edge&sap-theme=sap_fiori_3_dark&sap-touch=0")
# Switch to new tab call\ function
def switch_new_tab():
    WebDriverWait(driver, 20).until(lambda d: len(d.window_handles) > 1)
    new_tab = [w for w in driver.window_handles if w != original_window][0]
    driver.switch_to.window(new_tab)  

# Interact with page
iframe = wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="application-EWMWarehouse-monitor-iframe"]')))
driver.switch_to.frame(iframe)
print("Switched into iframe successfully")

click_body = wait.until(EC.visibility_of_element_located((By.XPATH, '/html/body')))
time.sleep(6)
click_body.send_keys(Keys.TAB * 6)
time.sleep(1)
pyautogui.hotkey("shift", "f1")
time.sleep(1)


### find the scroll bar to bring the physical inventory product progress into view ### WORKS
target_xpath = '//*[@id="tree#C107#232#1#1#i"]'

for _ in range(10):  # safety limit
    try:
        target = driver.find_element(By.XPATH, target_xpath)
        if target.is_displayed():
            break
    except:
        pass

    scroll_bar = wait.until(EC.element_to_be_clickable(
        (By.XPATH, '//*[@id="tree#C107_vscroll-hdl"]')
    ))

    actions.click_and_hold(scroll_bar) \
        .move_by_offset(0, -75) \
        .release() \
        .perform()

    time.sleep(0.2)
physical_stock = wait.until(EC.element_to_be_clickable((By.XPATH, "//span[normalize-space()='Physical Stock']")))
actions.double_click(physical_stock).perform()
product_box = wait.until(EC.element_to_be_clickable((By.XPATH, '//*[@id="M1:46:::13:34-r"]/tbody/tr/td[1]')))
print("Found product box")
product_box.click()
time.sleep(0.5)
pyautogui.press("f8")
time.sleep(1)
pyautogui.keyDown("shift")
pyautogui.press("tab")
pyautogui.keyUp("shift")
time.sleep(0.5)
pyautogui.press("enter")
time.sleep(1)


########
#######_________need a scroll loop function that works #####


#clicks into the table and makes a scroll function happen only works with physical stock tab
scroll_function = wait.until(
    EC.presence_of_element_located(
        (By.XPATH, '//*[@id="grid#C113#0,1-CONTENT-4"]')
    )
)


    # force the clicks with JavaScript
driver.execute_script("""
        arguments[0].click();
    """, scroll_function)

print("JavaScript click executed")
time.sleep(1)
pyautogui.press('tab')          

time.sleep(8)
def scrolls_page():

    try:
        for _ in range(1):
            
            pyautogui.press('pagedown')
            
    except ElementNotInteractableException:
        print("did the error ")



seen = set()
data = []


no_new_scrolls = 0
# Looks for starting point if one was provide
if start_point:
    print(f"Searching for starting GP: {start_value}")

    start_found = False
    no_new_scrolls = 0

    while not start_found:
        gp_cells = driver.find_elements(By.XPATH, "//span[contains(@id,',1#if')]")

        for gp_numbers in gp_cells:
            gp = gp_numbers.text.strip()

            if gp == start_value:
                print(f"Found starting GP: {gp}")
                start_found = True
                break  # exit FOR loop

        if start_found:
            break  # exit WHILE loop

        # scroll only AFTER checking all visible rows
        scrolls_page()
        time.sleep(2)

        # optional safety (prevents infinite loop)
        no_new_scrolls += 1
        if no_new_scrolls > 50:
            print("Start GP not found after scrolling.")
            break
            

        
while True:

    new_found = False

    #  STEP 1: scrape visible rows
    gp_cells = driver.find_elements(By.XPATH, "//span[contains(@id,',1#if')]")

    for gp_el in gp_cells:
        gp = gp_el.text.strip()

        if not gp or gp in seen:
            continue

        seen.add(gp)
        new_found = True

        row = gp_el.get_attribute("id").split("#")[2].split(",")[0]

        try:
            location = driver.find_element(
                By.XPATH, f"//span[contains(@id,'#{row},2#if')]"
            ).text.strip()

            qty_raw = driver.find_element(
                By.XPATH, f"//span[contains(@id,'#{row},7#if')]"
            ).text.strip()

            qty = qty_raw.split(".")[0]

            data.append((gp, location, qty))
            print(((gp, location, qty)))

        except:
            continue

    #  STEP 2: stop condition logic
    if not new_found:
        no_new_scrolls += 1
    else:
        no_new_scrolls = 0

    if no_new_scrolls >= 3:
        break
    # starts cycle counting each set 

    #  CALL YOUR FUNCTION HERE
    scrolls_page()
    time.sleep(1)

print(f"Total rows collected: {len(data)}")
#starts running through rf with the data
driver.close()
driver.switch_to.window(original_window)
# Click Test RF and switch to new tab
# open new tab and wait for it
driver.execute_script("window.open('');")
wait.until(EC.number_of_windows_to_be(2))

# switch to the new tab
new_tab = [w for w in driver.window_handles if w != original_window][0]
driver.switch_to.window(new_tab)

# now navigates to test rf monitor
driver.get("https://prod.gpfiori.com/sap/bc/ui2/flp#EWMSystem-testRFEnvironment?sap-ui-tech-hint=GUI&sap-ie=edge&sap-theme=sap_fiori_3_dark&sap-touch=0")
iframe_2 = wait.until(EC.presence_of_element_located((By.XPATH, '//*[@id="application-EWMSystem-testRFEnvironment-iframe"]')))
driver.switch_to.frame(iframe_2)
print("Switched into iframe successfully")

try:
    input_box = wait.until(EC.visibility_of_element_located((By.XPATH, '//*[@id="M0:46:1::0:11"]')))
    input_box.send_keys(Keys.ENTER)
except Exception as e:
    print("Enter Hit")
#filters out any rebuilt ids
filtered_data = [] 
for gp, location, qty in data:
    if gp not in rebuilt_gp_ids:
        filtered_data.append((gp, location, qty))




for gp, location, qty in filtered_data:

    menu_box = wait.until(
        EC.element_to_be_clickable((By.XPATH, '//*[@id="M0:46:1::6:12"]'))
    )

    menu_box_found = True

    menu_box.click()
    menu_box.send_keys("514")
    menu_box.send_keys(Keys.ENTER)

    bin_location = wait.until(
        EC.element_to_be_clickable((By.XPATH, '//*[@id="M0:46:1::0:8"]'))
    )

    bin_location.click()
    bin_location.send_keys(location)

    gp_box = wait.until(
        EC.element_to_be_clickable((By.XPATH, '//*[@id="M0:46:1::1:8"]'))
    )

    gp_box.click()
    gp_box.send_keys(gp)
    gp_box.send_keys(Keys.ENTER)

    time.sleep(1)

    create = wait.until(
        EC.visibility_of_element_located((By.XPATH, '//*[@id="M0:46:1::0:27"]'))
    )

    create.click()
    create.send_keys(Keys.F1)

    time.sleep(2)

    gp_verification = wait.until(
        EC.element_to_be_clickable((By.XPATH, '//*[@id="M0:46:1::2:19"]'))
    )

    gp_verification.click()

    pyautogui.write(gp)

    time.sleep(2)

    pyautogui.press("enter")

    time.sleep(2)

    pyautogui.write("new")

    time.sleep(2)

    pyautogui.press("enter")

    time.sleep(2)

    pyautogui.write(qty)

    pyautogui.press('enter')

    time.sleep(2)

    pyautogui.press('f11')

    time.sleep(3)

    try:
        # short wait to see if normal menu comes back
        WebDriverWait(driver, 1).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="M0:46:1::6:12"]'))
        )

        # normal menu appeared
        time.sleep(2)

    except:
        # different menu appeared instead
        pyautogui.press("tab")

        time.sleep(2)


        pyautogui.press('enter')

        time.sleep(3)
print("cycle count complete")
input("Press Enter to exit...")
        


    # run and gather data 

while True:
    try:
        _ = driver.title  # will fail if window closed
        time.sleep(1)
    except:
        break