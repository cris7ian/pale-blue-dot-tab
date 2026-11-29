"""Smoke-test a temporary Firefox installation. Run with uv run --with selenium."""
import sys

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import Select, WebDriverWait


def check(zip_path):
    options = webdriver.FirefoxOptions()
    options.add_argument('-headless')
    service = Service(service_args=['--allow-system-access'])
    options.set_preference('intl.accept_languages', 'en-US,en')
    with webdriver.Firefox(options=options, service=service) as driver:
        def answer_permission(allow):
            with driver.context(driver.CONTEXT_CHROME):
                wait.until(lambda d: d.execute_script('return PopupNotifications.panel.state === "open"'))
                driver.execute_script('''
                    const notification = document.getElementById('addon-webext-permissions-notification');
                    (arguments[0] ? notification.button : notification.secondaryButton).click();
                ''', allow)

        wait = WebDriverWait(driver, 15)
        assert driver.install_addon(zip_path, temporary=True) == 'pale-blue-dot-tab@salsaparapizza.com'
        with driver.context(driver.CONTEXT_CHROME):
            driver.execute_script("const tab = gBrowser.addTrustedTab(BROWSER_NEW_TAB_URL); gBrowser.selectedTab = tab;")
        driver.switch_to.window(driver.window_handles[-1])
        wait.until(lambda d: d.find_element(By.ID, 'globe').is_displayed())
        assert driver.execute_script('return location.protocol') == 'moz-extension:'
        assert driver.execute_async_script('const done = arguments[0]; browser.permissions.getAll().then(done);').get('permissions', []) == []
        assert driver.find_element(By.ID, 'place-name').text == 'Set location'
        driver.find_element(By.ID, 'weather-place').click()
        driver.find_element(By.ID, 'locate').click()
        answer_permission(False)
        wait.until(lambda d: 'permission denied' in d.find_element(By.ID, 'location-status').text)
        driver.find_element(By.ID, 'city-query').send_keys('Madrid')
        driver.find_element(By.CSS_SELECTOR, '#city-search button').click()
        answer_permission(False)
        wait.until(lambda d: d.find_element(By.ID, 'location-status').text == 'City search permission denied.')
        driver.find_element(By.CSS_SELECTOR, '#city-search button').click()
        answer_permission(True)
        wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, '#city-results button'))[0].click()
        wait.until(lambda d: d.find_element(By.ID, 'weather-temp').text.lstrip('-').isdigit())
        assert driver.find_element(By.ID, 'place-name').text == 'Madrid'
        driver.find_element(By.ID, 'settings-open').click()
        assert Select(driver.find_element(By.ID, 'temperature-unit')).first_selected_option.get_attribute('value') == 'celsius'
        Select(driver.find_element(By.ID, 'temperature-unit')).select_by_value('fahrenheit')
        Select(driver.find_element(By.ID, 'language')).select_by_value('uk')
        wait.until(lambda d: d.find_element(By.TAG_NAME, 'html').get_attribute('lang') == 'uk')
        wait.until(lambda d: d.find_element(By.ID, 'weather-unit').text == '°F')
        assert driver.find_element(By.ID, 'settings-open').get_attribute('aria-label') == 'Налаштування'
        print('Firefox: new-tab override, optional location and city-search consent, live weather, and persisted language and temperature preferences.')


if __name__ == '__main__':
    from pathlib import Path
    check(str(Path(sys.argv[1]).resolve()))
