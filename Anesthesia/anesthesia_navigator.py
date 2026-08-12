from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


CMS_URL = (
    "https://www.cms.gov/"
    "anesthesiologists-information-center"
)


def open_anesthesia_file(
    driver,
    file_name
):

    wait = WebDriverWait(
        driver,
        30
    )

    print(
        f"Opening : {file_name}"
    )

    driver.get(
        CMS_URL
    )

    wait.until(
        EC.presence_of_element_located(
            (By.TAG_NAME, "body")
        )
    )

    link = wait.until(
        EC.presence_of_element_located(
            (
                By.XPATH,
                f"//a[normalize-space()="
                f"'{file_name} (ZIP)']"
            )
        )
    )

    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center'});",
        link
    )

    print(
        f"✓ Found exact {file_name} ZIP"
    )

    return link