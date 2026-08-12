import pymysql


HOST = "127.0.0.1"
PORT = 3306

USER = "root"
PASSWORD = "Supriii@123"

DATABASE = "cms_fee_schedule"


def get_connection():

    return pymysql.connect(
        host=HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        database=DATABASE,
        autocommit=True
    )