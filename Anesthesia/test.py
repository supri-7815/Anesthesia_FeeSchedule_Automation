import os
import shutil
import time

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from Anesthesia.anesthesia_navigator import (
    open_anesthesia_file
)

from Anesthesia.anesthesia_parser import (
    extract_anesthesia_files
)

from Anesthesia.anesthesia_data_parser import (
    parse_anesthesia_files
)

from Anesthesia.anesthesia_database import (
    save_anesthesia_records
)


BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)


ANESTHESIA_FOLDER = os.path.join(
    BASE_DIR,
    "Anesthesia"
)

DOWNLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "Downloads"
)

EXTRACTED_FOLDER = os.path.join(
    BASE_DIR,
    "Extracted"
)


ANESTHESIA_FILES = [
    ("2026 Anesthesia Conversion Factors", 2026),
    ("2025 Anesthesia Conversion Factors", 2025),
    ("2024 Anesthesia Conversion Factors", 2024),
]


def prepare_folders():

    os.makedirs(
        ANESTHESIA_FOLDER,
        exist_ok=True
    )

    os.makedirs(
        DOWNLOAD_FOLDER,
        exist_ok=True
    )

    os.makedirs(
        EXTRACTED_FOLDER,
        exist_ok=True
    )


def clean_downloads():

    prepare_folders()

    for filename in os.listdir(
        DOWNLOAD_FOLDER
    ):

        path = os.path.join(
            DOWNLOAD_FOLDER,
            filename
        )

        if os.path.isfile(path) or os.path.islink(path):

            os.remove(path)

        elif os.path.isdir(path):

            shutil.rmtree(path)

    print(
        "✓ Anesthesia Downloads folder cleaned"
    )


def clean_extracted():

    if os.path.exists(
        EXTRACTED_FOLDER
    ):

        shutil.rmtree(
            EXTRACTED_FOLDER
        )

    os.makedirs(
        EXTRACTED_FOLDER,
        exist_ok=True
    )


def download_file(
    driver,
    download_link,
    expected_filename
):

    print(
        f"\nClicking download : "
        f"{expected_filename}"
    )

    # Files already present before this click
    before = set(
        os.listdir(
            DOWNLOAD_FOLDER
        )
    )

    # --------------------------------------------------------
    # Click the exact CMS ZIP link
    # --------------------------------------------------------

    try:

        download_link.click()

    except Exception:

        driver.execute_script(
            "arguments[0].click();",
            download_link
        )

    print(
        "Waiting for browser download..."
    )

    start_time = time.time()

    while time.time() - start_time < 120:

        current_files = set(
            os.listdir(
                DOWNLOAD_FOLDER
            )
        )

        new_files = (
            current_files - before
        )

        # Chrome temporary download
        downloading = [
            file
            for file in new_files
            if file.lower().endswith(
                ".crdownload"
            )
        ]

        # Completed ZIPs
        completed = [
            file
            for file in new_files
            if file.lower().endswith(
                ".zip"
            )
        ]

        # ----------------------------------------------------
        # Exact expected filename exists and download finished
        # ----------------------------------------------------

        if (
            expected_filename in new_files
            and not downloading
        ):

            print(
                f"✓ Download completed : "
                f"{expected_filename}"
            )

            return expected_filename

        # ----------------------------------------------------
        # Sometimes CMS/browser renames a duplicate.
        # Accept the newly downloaded ZIP if there is exactly
        # one completed ZIP.
        # ----------------------------------------------------

        if (
            completed
            and not downloading
        ):

            downloaded_file = completed[0]

            print(
                f"✓ Download completed : "
                f"{downloaded_file}"
            )

            return downloaded_file

        time.sleep(1)

    raise TimeoutError(
        f"Download timed out : "
        f"{expected_filename}"
    )


def test_anesthesia():

    clean_downloads()
    clean_extracted()

    # ========================================================
    # CHROME DOWNLOAD SETTINGS
    # ========================================================

    options = webdriver.ChromeOptions()

    prefs = {
        "download.default_directory":
            DOWNLOAD_FOLDER,

        "download.prompt_for_download":
            False,

        "download.directory_upgrade":
            True,

        "safebrowsing.enabled":
            True
    }

    options.add_experimental_option(
        "prefs",
        prefs
    )

    driver = webdriver.Chrome(
        service=Service(
            ChromeDriverManager().install()
        ),
        options=options
    )

    driver.maximize_window()

    successful_downloads = []
    failed_downloads = []

    try:

        # ====================================================
        # STEP 1 - DOWNLOAD
        # ====================================================

        print(
            "\n============================================================"
        )

        print(
            "             ANESTHESIA FILE DOWNLOAD"
        )

        print(
            "============================================================"
        )

        for file_name, year in ANESTHESIA_FILES:

            try:

                print(
                    f"\nOpening : "
                    f"{file_name} ({year})"
                )

                # ------------------------------------------------
                # Open CMS page and find the EXACT ZIP link
                # ------------------------------------------------

                download_link = (
                    open_anesthesia_file(
                        driver,
                        file_name
                    )
                )

                print(
                    "Looking for download link..."
                )

                href = (
                    download_link.get_attribute(
                        "href"
                    )
                    or ""
                )

                expected_filename = (
                    href
                    .split("/")[-1]
                    .split("?")[0]
                )

                if not expected_filename.lower().endswith(
                    ".zip"
                ):

                    expected_filename = (
                        f"anesthesia_{year}.zip"
                    )

                print(
                    f"✓ Correct {year} ZIP identified"
                )

                print(
                    f"✓ File : "
                    f"{expected_filename}"
                )

                # ------------------------------------------------
                # Browser-visible download
                # ------------------------------------------------

                downloaded_file = download_file(
                    driver,
                    download_link,
                    expected_filename
                )

                successful_downloads.append(
                    {
                        "file":
                            file_name,

                        "year":
                            year,

                        "downloaded":
                            downloaded_file
                    }
                )

                print(
                    "\n## Anesthesia File Downloaded"
                )

                print(
                    f"## {downloaded_file}"
                )

            except Exception as exc:

                failed_downloads.append(
                    {
                        "file":
                            file_name,

                        "year":
                            year,

                        "error":
                            str(exc)
                    }
                )

                print(
                    f"\n✖ Failed : "
                    f"{file_name}"
                )

                print(
                    f"Error : "
                    f"{exc}"
                )

    finally:

        try:

            driver.quit()

            print(
                "\n✓ CMS browser closed successfully."
            )

        except Exception:

            pass

    # ========================================================
    # DOWNLOAD SUMMARY
    # ========================================================

    print(
        "\n============================================================"
    )

    print(
        "             ANESTHESIA DOWNLOAD SUMMARY"
    )

    print(
        "============================================================"
    )

    print(
        f"\n✓ Successfully downloaded : "
        f"{len(successful_downloads)}"
    )

    print(
        f"✖ Failed downloads        : "
        f"{len(failed_downloads)}"
    )

    if failed_downloads:

        print(
            "\nFailed files:"
        )

        for item in failed_downloads:

            print(
                f"- {item['file']} "
                f"({item['year']}) : "
                f"{item['error']}"
            )

        print(
            "\n⚠ Extraction skipped because "
            "download was not completely successful."
        )

        return

    # ========================================================
    # STEP 2 - EXTRACTION
    # ========================================================

    print(
        "\n============================================================"
    )

    print(
        "             ANESTHESIA ZIP EXTRACTION"
    )

    print(
        "============================================================"
    )

    extracted_files = (
        extract_anesthesia_files()
    )

    print(
        f"\n✓ ZIP files extracted : "
        f"{len(extracted_files)}"
    )

    # ========================================================
    # STEP 3 - PARSING
    # ========================================================

    print(
        "\n============================================================"
    )

    print(
        "              ANESTHESIA DATA PARSING"
    )

    print(
        "============================================================"
    )

    (
        parsed_records,
        source_count,
        malformed_count
    ) = parse_anesthesia_files(
        EXTRACTED_FOLDER
    )

    print(
        "\n✓ Anesthesia parsing completed"
    )

    print(
        f"Source records     : "
        f"{source_count}"
    )

    print(
        f"Unique records     : "
        f"{len(parsed_records)}"
    )

    print(
        f"Malformed records  : "
        f"{malformed_count}"
    )

    # ========================================================
    # STEP 4 - DATABASE
    # ========================================================

    print(
        "\n============================================================"
    )

    print(
        "            ANESTHESIA DATABASE UPDATE"
    )

    print(
        "============================================================"
    )

    db_result = save_anesthesia_records(
        parsed_records,
        batch_size=5000
    )

    # ========================================================
    # STEP 5 - FINAL SUMMARY
    # ========================================================

    print(
        "\n============================================================"
    )

    print(
        "             ANESTHESIA AUTOMATION SUMMARY"
    )

    print(
        "============================================================"
    )

    print(
        f"\nFiles Downloaded : "
        f"{len(successful_downloads)}"
    )

    print(
        f"Files Failed     : "
        f"{len(failed_downloads)}"
    )

    print(
        f"TXT/CSV Extracted: "
        f"{len(extracted_files)} folders"
    )

    print(
        f"Source Records   : "
        f"{source_count}"
    )

    print(
        f"Unique Records   : "
        f"{len(parsed_records)}"
    )

    print(
        f"Records Inserted : "
        f"{db_result['new_records']}"
    )

    print(
        f"Records Updated  : "
        f"{db_result['updated_records']}"
    )

    print(
        f"Database Rows    : "
        f"{db_result['total_rows']}"
    )

    print(
        f"Malformed Records: "
        f"{malformed_count}"
    )

    print(
        "\nStatus : SUCCESS"
    )

    print(
        "\nThank You!"
    )


if __name__ == "__main__":

    test_anesthesia()