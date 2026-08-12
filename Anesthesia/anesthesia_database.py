from database import get_connection


def create_anesthesia_table():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ANESTHESIA_DATA (

            PRICING_YEAR INT NOT NULL,

            CONTRACTOR VARCHAR(20) NOT NULL,

            LOCALITY VARCHAR(20),

            LOCALITY_NAME VARCHAR(150),

            WORK_GPCI DECIMAL(10,3),

            PE_GPCI DECIMAL(10,3),

            MP_GPCI DECIMAL(10,3),

            NON_QUALIFYING_APM_CF DECIMAL(12,4),

            QUALIFYING_APM_CF DECIMAL(12,4),

            PRIMARY KEY (
                PRICING_YEAR,
                CONTRACTOR
            )

        ) ENGINE=InnoDB
    """)

    connection.commit()

    cursor.close()
    connection.close()


def save_anesthesia_records(
    records,
    batch_size=5000
):

    create_anesthesia_table()

    connection = get_connection()
    cursor = connection.cursor()

    records.sort(
        key=lambda record: (
            record["PRICING_YEAR"],
            record["CONTRACTOR"]
        )
    )

    total = len(records)

    print("\n============================================================")
    print("             ANESTHESIA DATABASE UPDATE")
    print("============================================================")

    print(
        f"\nAnesthesia records received : {total}"
    )

    # ========================================================
    # STAGING TABLE
    # ========================================================

    cursor.execute("""
        DROP TEMPORARY TABLE IF EXISTS anesthesia_stage
    """)

    cursor.execute("""
        CREATE TEMPORARY TABLE anesthesia_stage (

            PRICING_YEAR INT NOT NULL,

            CONTRACTOR VARCHAR(20) NOT NULL,

            LOCALITY VARCHAR(20),

            LOCALITY_NAME VARCHAR(150),

            WORK_GPCI DECIMAL(10,3),

            PE_GPCI DECIMAL(10,3),

            MP_GPCI DECIMAL(10,3),

            NON_QUALIFYING_APM_CF DECIMAL(12,4),

            QUALIFYING_APM_CF DECIMAL(12,4),

            PRIMARY KEY (
                PRICING_YEAR,
                CONTRACTOR
            )

        ) ENGINE=InnoDB
    """)

    # ========================================================
    # LOAD STAGING
    # ========================================================

    stage_query = """
        INSERT INTO anesthesia_stage
        (
            PRICING_YEAR,
            CONTRACTOR,
            LOCALITY,
            LOCALITY_NAME,
            WORK_GPCI,
            PE_GPCI,
            MP_GPCI,
            NON_QUALIFYING_APM_CF,
            QUALIFYING_APM_CF
        )
        VALUES
        (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """

    print("\nLoading anesthesia staging table...")

    for start in range(
        0,
        total,
        batch_size
    ):

        batch = records[
            start:start + batch_size
        ]

        data = [
            (
                record["PRICING_YEAR"],
                record["CONTRACTOR"],
                record["LOCALITY"],
                record["LOCALITY_NAME"],
                record["WORK_GPCI"],
                record["PE_GPCI"],
                record["MP_GPCI"],
                record["NON_QUALIFYING_APM_CF"],
                record["QUALIFYING_APM_CF"]
            )
            for record in batch
        ]

        cursor.executemany(
            stage_query,
            data
        )

        print(
            f"Staging : "
            f"{min(start + batch_size, total)}"
            f"/{total}"
        )

    connection.commit()

    # ========================================================
    # UPDATE EXISTING
    # ========================================================

    print(
        "\nUpdating existing anesthesia records..."
    )

    cursor.execute("""
        UPDATE ANESTHESIA_DATA a

        INNER JOIN anesthesia_stage s

            ON a.PRICING_YEAR = s.PRICING_YEAR
           AND a.CONTRACTOR = s.CONTRACTOR

        SET
            a.LOCALITY = s.LOCALITY,
            a.LOCALITY_NAME = s.LOCALITY_NAME,
            a.WORK_GPCI = s.WORK_GPCI,
            a.PE_GPCI = s.PE_GPCI,
            a.MP_GPCI = s.MP_GPCI,
            a.NON_QUALIFYING_APM_CF =
                s.NON_QUALIFYING_APM_CF,
            a.QUALIFYING_APM_CF =
                s.QUALIFYING_APM_CF
    """)

    updated_records = cursor.rowcount

    connection.commit()

    print(
        f"Updated anesthesia records : "
        f"{updated_records}"
    )

    # ========================================================
    # INSERT NEW
    # ========================================================

    print(
        "\nInserting new anesthesia records..."
    )

    cursor.execute("""
        INSERT INTO ANESTHESIA_DATA
        (
            PRICING_YEAR,
            CONTRACTOR,
            LOCALITY,
            LOCALITY_NAME,
            WORK_GPCI,
            PE_GPCI,
            MP_GPCI,
            NON_QUALIFYING_APM_CF,
            QUALIFYING_APM_CF
        )

        SELECT
            s.PRICING_YEAR,
            s.CONTRACTOR,
            s.LOCALITY,
            s.LOCALITY_NAME,
            s.WORK_GPCI,
            s.PE_GPCI,
            s.MP_GPCI,
            s.NON_QUALIFYING_APM_CF,
            s.QUALIFYING_APM_CF

        FROM anesthesia_stage s

        LEFT JOIN ANESTHESIA_DATA a

            ON a.PRICING_YEAR = s.PRICING_YEAR
           AND a.CONTRACTOR = s.CONTRACTOR

        WHERE a.CONTRACTOR IS NULL
    """)

    new_records = cursor.rowcount

    connection.commit()

    print(
        f"New anesthesia records : "
        f"{new_records}"
    )

    # ========================================================
    # FINAL COUNT
    # ========================================================

    cursor.execute("""
        SELECT COUNT(*)
        FROM ANESTHESIA_DATA
    """)

    total_rows = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    print("\n------------------------------------------------------------")

    print(
        f"New records       : {new_records}"
    )

    print(
        f"Updated records   : {updated_records}"
    )

    print(
        f"Records processed : {total}"
    )

    print(
        f"Total rows        : {total_rows}"
    )

    print(
        "\nAnesthesia database update completed successfully."
    )

    return {
        "processed": total,
        "new_records": new_records,
        "updated_records": updated_records,
        "total_rows": total_rows
    }


def get_anesthesia_records():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            PRICING_YEAR,
            CONTRACTOR,
            LOCALITY,
            LOCALITY_NAME,
            WORK_GPCI,
            PE_GPCI,
            MP_GPCI,
            NON_QUALIFYING_APM_CF,
            QUALIFYING_APM_CF

        FROM ANESTHESIA_DATA

        ORDER BY
            PRICING_YEAR,
            CONTRACTOR
    """)

    records = cursor.fetchall()

    cursor.close()
    connection.close()

    return records