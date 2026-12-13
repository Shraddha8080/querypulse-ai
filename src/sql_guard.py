import re
import sqlparse

FORBIDDEN_KEYWORDS = {
    "DROP",
    "DELETE",
    "UPDATE",
    "INSERT",
    "ALTER",
    "TRUNCATE",
    "REPLACE",
    "CREATE",
    "ATTACH",
    "DETACH",
    "PRAGMA",
    "GRANT",
    "REVOKE",
}


def is_safe_sql(sql: str) -> tuple[bool, str]:
    if not sql or not sql.strip():
        return False, "Empty SQL query."

    cleaned = sql.strip()
    statements = [s for s in sqlparse.parse(cleaned) if str(s).strip()]
    if not statements:
        return False, "No valid SQL statement found."

    if len(statements) > 1:
        return False, "Multiple SQL statements are not allowed."

    stmt = statements[0]
    stmt_type = stmt.get_type()
    first_word_match = re.match(r"^\s*([A-Za-z]+)", cleaned)
    first_word = first_word_match.group(1).upper() if first_word_match else ""

    if stmt_type != "SELECT" and first_word not in {"SELECT", "WITH"}:
        return False, f"Only SELECT queries are allowed. Detected: {stmt_type or first_word}"

    for token in stmt.flatten():
        upper_val = token.value.strip().upper()
        if upper_val in FORBIDDEN_KEYWORDS:
            return False, f"Forbidden SQL keyword detected: {token.value}"

    return True, "Safe"