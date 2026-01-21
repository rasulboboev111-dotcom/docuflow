import sqlite3
conn = sqlite3.connect('db.sqlite3')
cur = conn.cursor()
cur.execute("PRAGMA table_info(core_user)")
cols = [c[1] for c in cur.fetchall()]
print(f"Columns in core_user: {cols}")
conn.close()
