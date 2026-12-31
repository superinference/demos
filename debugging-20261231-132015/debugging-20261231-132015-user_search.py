import sqlite3


SEARCH_INPUT = "' OR 1=1 --"
USERS = [
    ("alice", "alice@example.com"),
    ("bob", "bob@example.com"),
    ("carol", "carol@example.com"),
]


def create_database():
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE users (name TEXT NOT NULL, email TEXT NOT NULL)")
    connection.executemany("INSERT INTO users VALUES (?, ?)", USERS)
    return connection


def vulnerable_search(connection, term):
    query = f"SELECT name, email FROM users WHERE name LIKE '%{term}%'"
    return connection.execute(query).fetchall()


def parameterized_search(connection, term):
    query = "SELECT name, email FROM users WHERE name LIKE ?"
    return connection.execute(query, (f"%{term}%",)).fetchall()


def display_results(label, results, expected_count):
    actual_count = len(results)
    print(f"{label}: expected {expected_count}, actual {actual_count}")
    for name, email in results:
        print(f"  {name} <{email}>")
    return actual_count


def main():
    connection = create_database()
    print(f"Search input: {SEARCH_INPUT!r}")

    vulnerable_results = vulnerable_search(connection, SEARCH_INPUT)
    display_results("Before fix (vulnerable)", vulnerable_results, 1)
    print("Diagnosis: the input is interpolated directly into SQL, so it closes the string and adds OR 1=1.")
    print("Fix: replace SQL string construction with a parameterized query.")

    corrected_results = parameterized_search(connection, SEARCH_INPUT)
    corrected_count = display_results("After fix (parameterized)", corrected_results, 0)
    expected_corrected_count = 0
    result = "PASS" if corrected_count == expected_corrected_count else "FAIL"
    print(f"{result}: corrected expected {expected_corrected_count}, actual {corrected_count}")

    connection.close()


if __name__ == "__main__":
    main()
