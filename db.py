import mysql.connector

conn = mysql.connector.connect(
    host="127.0.0.1",
    user="root",
    password="",
    database="campus_link_ai"
)

cursor = conn.cursor(dictionary=True)
cursor.execute("SELECT user_id, full_name, email, role FROM users;")

for row in cursor.fetchall():
    print(row)

cursor.close()
conn.close()