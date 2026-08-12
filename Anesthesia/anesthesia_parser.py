import os
import zipfile


BASE_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

DOWNLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "Downloads"
)

EXTRACTED_FOLDER = os.path.join(
    BASE_DIR,
    "Extracted"
)


def extract_anesthesia_files():

    os.makedirs(
        EXTRACTED_FOLDER,
        exist_ok=True
    )

    # --------------------------------------------------------
    # Find only the correct 2024, 2025 and 2026 ZIP files
    # --------------------------------------------------------

    zip_files = []

    for filename in os.listdir(
        DOWNLOAD_FOLDER
    ):

        if not filename.lower().endswith(".zip"):
            continue

        lower_name = filename.lower()

        # 2026
        if (
            "2026" in lower_name
            and "2025" not in lower_name
        ):
            zip_files.append(
                filename
            )

        # 2025
        elif (
            "2025" in lower_name
            and "2026" not in lower_name
        ):
            zip_files.append(
                filename
            )

        # 2024
        elif (
            "2024" in lower_name
            and "2025" not in lower_name
            and "2026" not in lower_name
        ):
            zip_files.append(
                filename
            )

    # --------------------------------------------------------
    # Remove duplicate ZIPs
    # --------------------------------------------------------

    selected = {}

    for filename in zip_files:

        lower_name = filename.lower()

        if "2026" in lower_name:

            selected[2026] = filename

        elif "2025" in lower_name:

            selected[2025] = filename

        elif "2024" in lower_name:

            selected[2024] = filename

    selected_files = [
        selected[year]
        for year in [2024, 2025, 2026]
        if year in selected
    ]

    print(
        f"\n✓ Correct Anesthesia ZIPs found : "
        f"{len(selected_files)}"
    )

    extracted_folders = []

    # --------------------------------------------------------
    # Extract only the selected files
    # --------------------------------------------------------

    for filename in selected_files:

        zip_path = os.path.join(
            DOWNLOAD_FOLDER,
            filename
        )

        folder_name = os.path.splitext(
            filename
        )[0]

        output_folder = os.path.join(
            EXTRACTED_FOLDER,
            folder_name
        )

        os.makedirs(
            output_folder,
            exist_ok=True
        )

        print(
            f"\nExtracting : {filename}"
        )

        with zipfile.ZipFile(
            zip_path,
            "r"
        ) as zip_ref:

            zip_ref.extractall(
                output_folder
            )

        extracted_folders.append(
            output_folder
        )

        print(
            f"✓ Extracted : "
            f"{folder_name}"
        )

    print(
        "\n--------------------------------------------"
    )

    print(
        f"✓ ZIP files extracted : "
        f"{len(extracted_folders)}"
    )

    return extracted_folders


if __name__ == "__main__":

    extract_anesthesia_files()