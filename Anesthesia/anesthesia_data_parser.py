import os
import csv
import re
from decimal import Decimal, InvalidOperation


def normalize_string(value):
    if value is None:
        return None

    text = str(value).strip()

    # Remove formatting characters used in the TXT files
    text = text.replace('"', "")
    text = text.replace("*", "")
    text = text.strip()

    if not text or text == "-":
        return None

    return text


def normalize_decimal(value):
    if value is None:
        return None

    text = str(value).strip()

    text = text.replace('"', "")
    text = text.replace("*", "")
    text = text.replace(",", "")
    text = text.replace("$", "")
    text = text.strip()

    if not text or text == "-":
        return None

    try:
        return Decimal(text)
    except (InvalidOperation, ValueError):
        return None


# ============================================================
# FIND SOURCE FILES
# ============================================================

def find_anesthesia_source_files(extracted_folder):

    source_files = []

    for root, _, filenames in os.walk(extracted_folder):

        for filename in filenames:

            if filename.startswith("._"):
                continue

            lower_name = filename.lower()
            full_path = os.path.join(root, filename)

            # 2024 Jan-Mar
            if (
                lower_name.endswith(".txt")
                and "2024" in lower_name
                and "jan" in lower_name
                and "march" in lower_name
            ):
                source_files.append(
                    (2024, 1, full_path)
                )
                continue

            # 2024 Mar-Dec
            if (
                lower_name.endswith(".txt")
                and "2024" in lower_name
                and "march 9" in lower_name
                and "december 31" in lower_name
            ):
                source_files.append(
                    (2024, 2, full_path)
                )
                continue

            # 2025 Sheet 1
            if (
                lower_name.endswith(".txt")
                and "2025" in lower_name
                and "sheet 1" in lower_name
            ):
                source_files.append(
                    (2025, 1, full_path)
                )
                continue

            # 2026 CSV
            if (
                lower_name.endswith(".csv")
                and "2026" in lower_name
            ):
                source_files.append(
                    (2026, 1, full_path)
                )

    source_files.sort(
        key=lambda item: (
            item[0],
            item[1]
        )
    )

    return source_files


# ============================================================
# PARSE 2024 / 2025 TXT
# ============================================================

def parse_anesthesia_txt(path, pricing_year):

    records = []

    with open(
        path,
        "r",
        encoding="utf-16",
        errors="replace"
    ) as file:

        for raw_line in file:

            line = raw_line.strip()

            if not line:
                continue

            # Remove null characters if present
            line = line.replace("\x00", "")

            # Remove formatting characters
            line = line.strip('"').strip()

            if line.startswith("*"):
                line = line[1:].strip()

            if line.endswith("*"):
                line = line[:-1].strip()

            # Normalize tabs/spaces
            line = line.replace("\t", " ")

            line = re.sub(
                r"\s+",
                " ",
                line
            ).strip()

            lower_line = line.lower()

            # ------------------------------------------------
            # Skip headers/documentation
            # ------------------------------------------------

            if (
                "locality-adjusted anesthesia" in lower_line
                or "see tab" in lower_line
                or "for dates of service" in lower_line
                or "reflects" in lower_line
                or "updated" in lower_line
                or "contractor" in lower_line
            ):
                continue

            # ------------------------------------------------
            # Find:
            #
            # Contractor = 5 digits
            # Locality   = 2 characters
            # ------------------------------------------------

            match = re.match(
                r"^(\d{5})\s+([A-Za-z0-9]{2})\s+(.+)$",
                line
            )

            if not match:
                continue

            contractor = match.group(1)

            locality = match.group(2)

            remaining = match.group(3).strip()

            # ------------------------------------------------
            # Last 4 numeric values:
            #
            # Work GPCI
            # PE GPCI
            # MP GPCI
            # National Anes CF
            # ------------------------------------------------

            number_matches = re.findall(
                r"-?\d+(?:\.\d+)?",
                remaining
            )

            if len(number_matches) < 4:
                continue

            work_text = number_matches[-4]
            pe_text = number_matches[-3]
            mp_text = number_matches[-2]
            cf_text = number_matches[-1]

            work_gpci = normalize_decimal(
                work_text
            )

            pe_gpci = normalize_decimal(
                pe_text
            )

            mp_gpci = normalize_decimal(
                mp_text
            )

            national_cf = normalize_decimal(
                cf_text
            )

            if (
                work_gpci is None
                or pe_gpci is None
                or mp_gpci is None
                or national_cf is None
            ):
                continue

            # ------------------------------------------------
            # Locality name is everything before the final
            # four numeric fields.
            # ------------------------------------------------

            locality_name = remaining

            for value in [
                work_text,
                pe_text,
                mp_text,
                cf_text
            ]:

                position = locality_name.rfind(
                    value
                )

                if position == -1:
                    break

                locality_name = (
                    locality_name[:position]
                    .rstrip()
                )

            locality_name = (
                locality_name
                .strip()
                .strip("*")
                .strip()
            )

            if not locality_name:
                continue

            records.append(
                {
                    "PRICING_YEAR": pricing_year,

                    "CONTRACTOR": contractor,

                    "LOCALITY": locality,

                    "LOCALITY_NAME": locality_name,

                    "WORK_GPCI": work_gpci,

                    "PE_GPCI": pe_gpci,

                    "MP_GPCI": mp_gpci,

                    "NON_QUALIFYING_APM_CF":
                        national_cf,

                    "QUALIFYING_APM_CF":
                        None
                }
            )

    return records
def parse_2026_csv(path):

    records = []

    with open(
        path,
        "r",
        encoding="utf-8-sig",
        errors="ignore",
        newline=""
    ) as file:

        rows = list(
            csv.reader(file)
        )

    header_index = None

    for index, row in enumerate(rows):

        normalized = [
            str(value).strip().lower()
            for value in row
        ]

        if (
            "contractor" in normalized
            and "locality" in normalized
            and "locality name" in normalized
        ):
            header_index = index
            break

    if header_index is None:
        raise ValueError(
            "2026 Anesthesia CSV header not found."
        )

    headers = [
        str(value).strip()
        for value in rows[header_index]
    ]

    header_map = {
        header.lower(): index
        for index, header in enumerate(headers)
    }

    def get_value(
        row,
        name
    ):

        index = header_map.get(
            name.lower()
        )

        if index is None:
            return None

        if index >= len(row):
            return None

        return row[index]

    non_qualifying_index = None
    qualifying_index = None

    for header, index in header_map.items():

        if (
            "non-qualifying apm" in header
            and "anes cf" in header
        ):
            non_qualifying_index = index

        elif (
            "qualifying apm" in header
            and "anes cf" in header
        ):
            qualifying_index = index

    for row in rows[
        header_index + 1:
    ]:

        if not row:
            continue

        contractor = normalize_string(
            get_value(
                row,
                "contractor"
            )
        )

        if contractor is None:
            continue

        records.append(
            {
                "PRICING_YEAR": 2026,

                "CONTRACTOR":
                    contractor,

                "LOCALITY":
                    normalize_string(
                        get_value(
                            row,
                            "locality"
                        )
                    ),

                "LOCALITY_NAME":
                    normalize_string(
                        get_value(
                            row,
                            "locality name"
                        )
                    ),

                "WORK_GPCI":
                    normalize_decimal(
                        get_value(
                            row,
                            "2026 work gpci"
                        )
                    ),

                "PE_GPCI":
                    normalize_decimal(
                        get_value(
                            row,
                            "2026 pe gpci"
                        )
                    ),

                "MP_GPCI":
                    normalize_decimal(
                        get_value(
                            row,
                            "2026 mp gpci"
                        )
                    ),

                "NON_QUALIFYING_APM_CF":
                    (
                        normalize_decimal(
                            row[
                                non_qualifying_index
                            ]
                        )
                        if (
                            non_qualifying_index is not None
                            and
                            non_qualifying_index < len(row)
                        )
                        else None
                    ),

                "QUALIFYING_APM_CF":
                    (
                        normalize_decimal(
                            row[
                                qualifying_index
                            ]
                        )
                        if (
                            qualifying_index is not None
                            and
                            qualifying_index < len(row)
                        )
                        else None
                    )
            }
        )

    return records


# ============================================================
# MAIN PARSER
# ============================================================

def parse_anesthesia_files(
    extracted_folder
):

    source_files = find_anesthesia_source_files(
        extracted_folder
    )

    print(
        "\n============================================================"
    )
    print(
        "                  ANESTHESIA PARSING"
    )
    print(
        "============================================================"
    )

    print(
        f"\nSource files found : "
        f"{len(source_files)}"
    )

    latest_records = {}

    source_count = 0
    malformed_count = 0

    for pricing_year, order, path in source_files:

        filename = os.path.basename(path)

        print(
            f"\nParsing : {filename}"
        )

        try:

            if (
                pricing_year in (2024, 2025)
                and path.lower().endswith(".txt")
            ):

                records = parse_anesthesia_txt(
                    path,
                    pricing_year
                )

            elif (
                pricing_year == 2026
                and path.lower().endswith(".csv")
            ):

                records = parse_2026_csv(
                    path
                )

            else:

                records = []

        except Exception as exc:

            print(
                f"⚠ Parsing error : {exc}"
            )

            malformed_count += 1
            continue

        print(
            f"✓ Records found : "
            f"{len(records)}"
        )

        source_count += len(records)

        # ----------------------------------------------------
        # SAME YEAR + CONTRACTOR
        # LATER SOURCE WINS
        # ----------------------------------------------------

        for record in records:

            key = (
                record["PRICING_YEAR"],
                record["CONTRACTOR"]
            )

            latest_records[key] = record

    final_records = list(
        latest_records.values()
    )

    final_records.sort(
        key=lambda record: (
            record["PRICING_YEAR"],
            record["CONTRACTOR"]
        )
    )

    print(
        "\n------------------------------------------------------------"
    )

    print(
        f"Source records processed : "
        f"{source_count}"
    )

    print(
        f"Unique YEAR + CONTRACTOR: "
        f"{len(final_records)}"
    )

    print(
        f"Malformed records        : "
        f"{malformed_count}"
    )

    return (
        final_records,
        source_count,
        malformed_count
    )