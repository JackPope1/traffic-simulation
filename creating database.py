import sqlite3
# Connect to (or create) the database
conn = sqlite3.connect('user_simulations.db')
cursor = conn.cursor()

# Create Users table
cursor.execute('''
CREATE TABLE IF NOT EXISTS Users (
    userID INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL
)
''')

# Create Simulations table
cursor.execute('''
CREATE TABLE IF NOT EXISTS Simulations (
    simulationID INTEGER PRIMARY KEY AUTOINCREMENT,
    userID INTEGER,
    FOREIGN KEY(userID) REFERENCES Users(userID)
)
''')

# Save changes and close connection
conn.commit()
conn.close()
