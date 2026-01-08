import sqlite3

conn = sqlite3.connect("zomato.db")
cursor = conn.cursor()

# CREATE USERS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mobile TEXT UNIQUE,
    password TEXT
)
""")

# CREATE RESTAURANTS TABLE (UPDATED STRUCTURE)
cursor.execute("""
CREATE TABLE IF NOT EXISTS restaurants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    image TEXT,
    rating REAL,
    city TEXT
)
""")

# CREATE MENU TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS menu (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    restaurant_id INTEGER,
    dish TEXT,
    price INTEGER,
    rating REAL,
    image TEXT
)
""")

# INSERT SALEM RESTAURANTS
restaurants = [
    ("Saravana Bhavan", "saravana.jpg", 4.5, "Salem"),
    ("A2B", "a2b.jpg", 4.4, "Salem"),
    ("SS Hyderabad Biryani", "hyderabad.jpg", 4.3, "Salem"),
    ("Hotel Tamil Nadu", "tamilnadu.jpg", 4.0, "Salem"),
    ("Anjappar", "anjappar.jpg", 4.2, "Salem"),
    ("Salem RR Briyani", "rr.jpg", 4.6, "Salem")
]

cursor.executemany(
    "INSERT INTO restaurants (name, image, rating, city) VALUES (?,?,?,?)",
    restaurants
)

conn.commit()
conn.close()

print("Database created and Salem restaurants inserted successfully")
