import sys
import psycopg2
from psycopg2 import sql

DB_USER = None
DB_PASSWORD = None
DB_NAME = None
TABLE_NAME = None


# -----------------------------
# STEP 1: USER INPUT + VALIDATION
# -----------------------------
def connect_with_retry():
    global DB_USER, DB_PASSWORD
    while True:
        DB_USER = input("***** Enter PostgreSQL username: ").strip()
        DB_PASSWORD = input("***** Enter PostgreSQL password (Press enter if in case of no password) : ").strip()

        try:
            conn = psycopg2.connect(
                dbname="postgres",
                user=DB_USER,
                password=DB_PASSWORD,
                host="localhost",
                port="5432"
            )
            conn.close()
            print("***** Connection successful  *****")
            break

        except psycopg2.OperationalError:
            print(" !!!!!!!! Invalid username or password! Please try again.!!!!!!!!\n")


def db_connection():
    while True:
        choice_db = input("***** Do you want to use an existing database? (yes/no): ").strip().lower()

        if choice_db in ["yes", "no"]:
            return choice_db
            break
        else:
            print("***** Invalid input! Please enter only 'yes' or 'no'. ******")


# -----------------------------
# STEP 3: HANDLE DATABASE LOGIC
# -----------------------------
def handle_database(choice_db):
    global DB_NAME

    conn = psycopg2.connect(
        dbname="postgres",
        user=DB_USER,
        password=DB_PASSWORD,
        host="localhost",
        port="5432"
    )
    conn.autocommit = True
    cursor = conn.cursor()

    # -----------------------------
    # CASE 1: USER WANTS EXISTING DB
    # -----------------------------
    if choice_db == "yes":
        while True:
            DB_NAME = input("***** Enter existing database name: ").strip()

            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
            exists = cursor.fetchone()

            if exists:
                print(f"***** Connected to existing database '{DB_NAME}' *****")
                break

            else:
                print(f"***** Database '{DB_NAME}' does NOT exist  *****")

                # Ask if user wants to create it
                while True:
                    create_choice = input("***** Do you want to create this database? (yes/no): ").strip().lower()

                    if create_choice in ["yes", "no"]:
                        break
                    else:
                        print("***** Invalid input! Please enter only 'yes' or 'no'. ******")

                if create_choice == "yes":
                    cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DB_NAME)))
                    print(f"***** Database '{DB_NAME}' created successfully  *****")
                    break
                else:
                    print("***** Please enter database name again *****")

    # -----------------------------
    # CASE 2: USER WANTS NEW DB
    # -----------------------------
    else:
        while True:
            DB_NAME = input("***** Enter new database name to create: ").strip()

            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
            exists = cursor.fetchone()

            if not exists:
                cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DB_NAME)))
                print(f"***** Database '{DB_NAME}' created successfully ✅ *****")
                break
            else:
                print(f"***** Database '{DB_NAME}' already exists *****")

                # Ask user if they want to use it
                while True:
                    use_choice = input("***** Do you want to use this existing database? (yes/no): ").strip().lower()

                    if use_choice in ["yes", "no"]:
                        break
                    else:
                        print("***** Invalid input! Please enter only 'yes' or 'no'. ******")

                if use_choice == "yes":
                    print(f"***** Using existing database '{DB_NAME}' *****")
                    break
                else:
                    print("***** Please enter a different database name *****")

    cursor.close()
    conn.close()


# -----------------------------
# STEP 4: TABLE INPUT
# -----------------------------
def get_connection():
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host="localhost",
        port="5432"
    )


# -----------------------------
# STEP 5: CREATE TABLE IF NOT EXISTS
# -----------------------------
def create_table():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
                   SELECT EXISTS (SELECT
                                  FROM information_schema.tables
                                  WHERE table_name = %s)
                   """, (TABLE_NAME,))

    exists = cursor.fetchone()[0]

    if not exists:
        print("\n***** Define table columns (example: name VARCHAR(100), email VARCHAR(100))")
        columns = input("***** Enter columns: ")

        create_query = f"CREATE TABLE {TABLE_NAME} (id SERIAL PRIMARY KEY, {columns})"
        cursor.execute(create_query)
        conn.commit()
        print(f"*****Table '{TABLE_NAME}' created *****")
    else:
        print(f"***** Table '{TABLE_NAME}' already exists *****")

    cursor.close()
    conn.close()



# -----------------------------
# STEP 6: CRUD OPERATIONS
# -----------------------------
def insert_data():
    conn = get_connection()
    cursor = conn.cursor()

    # Get existing columns from table
    cursor.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_name = %s AND column_name != 'id'
        ORDER BY ordinal_position
    """, (TABLE_NAME,))
    existing_columns = [col[0] for col in cursor.fetchall()]

    print(f"\n***** Available columns: {', '.join(existing_columns)}")

    while True:
        columns = input("***** Enter column names (comma separated): ").strip()
        col_list = [c.strip() for c in columns.split(",")]

        # Validate column names
        invalid_cols = [c for c in col_list if c not in existing_columns]
        if invalid_cols:
            print(f"!!!!! Invalid column names: {', '.join(invalid_cols)}. Please try again.")
            continue

        values = input("***** Enter values (comma separated): ").strip()
        val_list = [v.strip() for v in values.split(",")]

        # Check if number of values matches columns
        if len(col_list) != len(val_list):
            print("!!!!! Number of values does not match number of columns. Please try again.")
            continue

        try:
            placeholders = ", ".join(["%s"] * len(val_list))
            query = f"INSERT INTO {TABLE_NAME} ({', '.join(col_list)}) VALUES ({placeholders})"
            cursor.execute(query, val_list)
            conn.commit()
            print("***** Data inserted successfully!")
            break
        except psycopg2.Error as e:
            print(f"!!!! Database error: {e}")
            print("!!!!! Please try again.!!!!! ")

    cursor.close()
    conn.close()

def read_data():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(f"SELECT * FROM {TABLE_NAME}")
    rows = cursor.fetchall()

    print("\n**** Table Data:")
    for row in rows:
        print(row)

    cursor.close()
    conn.close()


def update_data():
    conn = get_connection()
    cursor = conn.cursor()

    column = input("***** Enter column to update: ")
    new_value = input("**** Enter new value: ")
    condition = input("**** Enter condition (example: id=1): ")

    query = f"UPDATE {TABLE_NAME} SET {column} = %s WHERE {condition}"
    cursor.execute(query, (new_value,))

    conn.commit()
    print("***** Data updated *****")

    cursor.close()
    conn.close()


def delete_data():
    conn = get_connection()
    cursor = conn.cursor()

    condition = input("***** Enter condition (example: id=1): ")

    query = f"DELETE FROM {TABLE_NAME} WHERE {condition}"
    cursor.execute(query)

    conn.commit()
    print("***** Data deleted ***** ")

    cursor.close()
    conn.close()

# -----------------------------
# STEP 7: SHOW DATABASE SUMMARY ON EXIT
# -----------------------------
def show_database_summary():
    try:
        conn = get_connection()
        cursor = conn.cursor()

        print(f"\nDatabase: {DB_NAME}\n")

        # Get all tables in the public schema
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        tables = [t[0] for t in cursor.fetchall()]

        if not tables:
            print("No tables found in this database.")
            return

        for tbl in tables:
            print(f"Table: {tbl}")
            cursor.execute(sql.SQL("SELECT * FROM {}").format(sql.Identifier(tbl)))
            rows = cursor.fetchall()
            if rows:
                # Get column names
                cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns
                    WHERE table_name = %s
                    ORDER BY ordinal_position
                """, (tbl,))
                columns = [c[0] for c in cursor.fetchall()]
                print(f"Columns: {', '.join(columns)}")
                for row in rows:
                    print(row)
            else:
                print("No data in this table.")
            print("-" * 40)

    except psycopg2.Error as e:
        print(f"Database error: {e}")
    finally:
        cursor.close()
        conn.close()

# -----------------------------
# STEP 8: make crud
# -----------------------------

def make_crud():
    filename = "crud_generated.py"

    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Fetch columns from table (excluding id)
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns
            WHERE table_name = %s AND column_name != 'id'
            ORDER BY ordinal_position
        """, (TABLE_NAME,))
        columns = [col[0] for col in cursor.fetchall()]

        if not columns:
            print("No columns found in table. Cannot generate CRUD.")
            return

        # Prepare column strings
        col_names = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))

        # Example variables
        example_vars = "\n".join([f"    example_{col} = 'test_{col}'" for col in columns])
        example_values = ", ".join([f"example_{col}" for col in columns])

        # Update set clause
        update_set = ", ".join([f"{col} = %s" for col in columns])
        update_values = ", ".join([f"example_{col}" for col in columns])

        crud_code = f'''import psycopg2

conn = psycopg2.connect(
    dbname="{DB_NAME}",
    user="{DB_USER}",
    password="{DB_PASSWORD}",
    host="localhost",
    port="5432"
)

# -----------------------------
# INSERT
# -----------------------------
def insert_data():
{example_vars}
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO {TABLE_NAME} ({col_names}) VALUES ({placeholders})""",
        ({example_values},)
    )
    conn.commit()


# -----------------------------
# SELECT
# -----------------------------
def read_data():
    cur = conn.cursor()
    cur.execute("SELECT * FROM {TABLE_NAME}")
    rows = cur.fetchall()
    for row in rows:
        print(row)


# -----------------------------
# UPDATE
# -----------------------------
def update_data():
{example_vars}
    cur = conn.cursor()
    cur.execute(
        """UPDATE {TABLE_NAME} SET {update_set} WHERE id = %s""",
        ({update_values}, 1)
    )
    conn.commit()


# -----------------------------
# DELETE
# -----------------------------
def delete_data():
    cur = conn.cursor()
    cur.execute("DELETE FROM {TABLE_NAME} WHERE id = %s", (1,))
    conn.commit()


if __name__ == "__main__":
    insert_data()
    read_data()
    update_data()
    delete_data()
'''

        with open(filename, "w") as f:
            f.write(crud_code)

        print(f"CRUD file '{filename}' created successfully!")

        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Error creating CRUD file: {e}")

# -----------------------------
# STEP 9: MENU
# -----------------------------
def main():
    print("\n===== PostgreSQL CRUD Tool =====\n")

    connect_with_retry()
    choice = db_connection()
    handle_database(choice)

    global TABLE_NAME
    TABLE_NAME = input("Enter table name: ")

    create_table()
    while True:
        print("\n***** ***** *****  MENU   *****  *****  *****")
        print("**\t\t\t\t1. Insert\t\t\t\t\t**")
        print("**\t\t\t\t2. Read\t\t\t\t\t\t**")
        print("**\t\t\t\t3. Update\t\t\t\t\t**")
        print("**\t\t\t\t4. Delete\t\t\t\t\t**")
        print("**\t\t\t\t5. Make CRUD File\t\t\t**")
        print("**\t\t\t\t6. Exit\t\t\t\t\t\t**")
        print("*****  *****  *****  +****  ***** *****  *****")

        choice = input("Enter choice: ")

        if choice == "1":
            insert_data()
        elif choice == "2":
            read_data()
        elif choice == "3":
            update_data()
        elif choice == "4":
            delete_data()
        elif choice == "5":
            make_crud()
        elif choice == "6":
            print("Exiting from your request..")
            print("\n***** ***** Database summary ***** *****  *****")
            show_database_summary()
            break
        else:
            print("Invalid choice !!!!!!")


if __name__ == "__main__":
    main()