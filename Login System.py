import tkinter as tk
from tkinter import messagebox
import sqlite3
import os
import subprocess
import json
import threading
subprocess.run(['py', 'creating database.py'])

def customHash(password):# Custom Hashing Function
    hashValue = 0
    salt = 7
    for char in password: #iterate through each character to the password
        hashValue ^= ord(char) #applies bitwise XOR function between current character and hashvalue(0)
        hashValue = (hashValue << 5) | (hashValue >> 3) #shifts the value left by 5, and then separately by 3, and then uses bitwise OR function on both values
        hashValue += salt #adds the salt value to the hash
    return hex(hashValue & 0xFFFFFFFF)[2:]  # converts final hash value to an unsigned integer and then hexadecimal without the '0x' prefix

def verifyCustomHash(storedHash, passwordAttempt): #verify if password attempt matches stored hash
    return storedHash == customHash(passwordAttempt)  # Ensure consistent hashing

def login(): # Function to handle login
    username = usernameEntry.get() #gets the username and password the user entered
    passwordAttempt = passwordEntry.get()
    # Connect to database and retrieve stored hash
    conn = sqlite3.connect("user_simulations.db")
    cursor = conn.cursor()
    cursor.execute("SELECT userID, password FROM Users WHERE username = ?", (username,))
    result = cursor.fetchone()
    
    if result:
        userID, storedHash = result
        if verifyCustomHash(storedHash, passwordAttempt): #verify the password
            openUserMenu(userID) #open user menu if login is successful
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")
    else:
        messagebox.showerror("Login Failed", "Invalid username or password.")
    
    conn.close() #close databse connection

def createAccount(): # Function to handle account creation
    username = usernameEntryCreate.get() #gets new username and password
    password = passwordEntryCreate.get()
    hashedPassword = customHash(password)  # Hash the password before storing
    #insert new account into database
    conn = sqlite3.connect('user_simulations.db')
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO Users (username, password) VALUES (?, ?)", (username, hashedPassword))
        conn.commit() #saves changes
        messagebox.showinfo("Account Created", "Account successfully created for " + username)
        switchToLogin() #switch back to login screen
    except sqlite3.IntegrityError: #handles duplicate username errors
        messagebox.showerror("Account Creation Failed", "Username already exists.")
    
    conn.close() #close database connection

def openUserMenu(userID): # Function to open the user menu after successful login
    # Destroy the root window to close the login window
    root.destroy()

    # Create a new window for the user menu
    userMenuWindow = tk.Tk()  # New root window
    userMenuWindow.title("User Menu")
    userMenuWindow.geometry("400x300")

    # Label showing user ID
    tk.Label(userMenuWindow, text=f"User ID: {userID}").pack(pady=10)

    # Button to create a new simulation (open the blank template)
    simID = getNextSimulationID(userID)
    createNewSimButton = tk.Button(
        userMenuWindow, 
        text="Create New Simulation", 
        command=lambda simID=simID: openBlankTemplate(userID, simID)
    )
    createNewSimButton.pack(pady=10)

    # Retrieve and show the files belonging to this user
    conn = sqlite3.connect("user_simulations.db")
    cursor = conn.cursor()
    cursor.execute("SELECT simulationID FROM Simulations WHERE userID = ?", (userID,))
    simulations = cursor.fetchall()
    conn.close()

    for i in range(len(simulations)):
        simulations[i] = simulations[i][0]
    print(simulations)

    # Check if simulations were found and display them
    if simulations:
        tk.Label(userMenuWindow, text="Your Simulations:").pack(pady=5)
        for simID in simulations:
            # Create a button for each simulation file
            fileButton = tk.Button(
                userMenuWindow, 
                text=f"Simulation {simID}", 
                command=lambda simID=simID: openFile(simID, userID)
            )
            fileButton.pack(pady=5)
    else:
        tk.Label(userMenuWindow, text="No simulations found for your account.").pack(pady=10)

    # Start the new window's event loop
    userMenuWindow.mainloop()
    
    
def getNextSimulationID(userID):
    conn = sqlite3.connect("user_simulations.db")
    cursor = conn.cursor()
    cursor.execute("SELECT MAX(simulationID) FROM Simulations WHERE userID = ?", (userID,))
    result = cursor.fetchone()
    conn.close()
    return result[0] + 1 if result[0] is not None else 1

def openBlankTemplate(userID, simID):
    templateFilePath = "BaseTemplate.py"
    
    if os.path.isfile(templateFilePath) and templateFilePath.endswith('.py'):  # Check if file exists and is a Python file        
        # Run the subprocess in a separate thread
        def runTemplate():
            try:
                subprocess.run(['py', templateFilePath, str(userID), str(simID)], shell=True, check=True)
                print("Opened blank simulation template.")
            except Exception as e:
                print(f"Error: {e}")
        
        threading.Thread(target=runTemplate).start()
    else:
        messagebox.showerror("Error", "Blank template file not found.")
# Function to open a simulation file with data
def openFile(simID, userID):
    try:
        # Load the base simulation template and merge it with database data
        baseFilePath = "BaseTemplate.py" 
        # Open the simulation with the temp data file as a parameter
        subprocess.Popen(['py', baseFilePath, str(userID), str(simID)], shell=True) #open the file and pass in the user and simulation ID as arguments
    except Exception as e:
        messagebox.showerror("Error", f"Error opening file: {str(e)}") #handles file opening error
# Function to switch to the login window
def switchToLogin():
    createFrame.pack_forget() #hides 'create account' window
    loginFrame.pack() #redisplays login window
# Function to switch to the create account window
def switchToCreateAccount():
    loginFrame.pack_forget() #hides the 'login' window
    createFrame.pack() #redisplays the 'create account' window
# Function to show or hide the password
def togglePasswordVisibility():
    if showPasswordVar.get(): #if the textbox is selected
        #shows the password in plain text
        passwordEntry.config(show="")
        passwordEntryCreate.config(show="")
    else: #show the password as *'s
        passwordEntry.config(show="*")
        passwordEntryCreate.config(show="*")

# Initialize the main application window
root = tk.Tk()
root.title("Login System")
root.geometry("400x250")

# Login Frame
loginFrame = tk.Frame(root)

tk.Label(loginFrame, text="Username:").grid(row=0, column=0, pady=10)
usernameEntry = tk.Entry(loginFrame)
usernameEntry.grid(row=0, column=1)

tk.Label(loginFrame, text="Password:").grid(row=1, column=0, pady=10)
passwordEntry = tk.Entry(loginFrame, show="*")
passwordEntry.grid(row=1, column=1)

# Checkbox to show or hide password
showPasswordVar = tk.BooleanVar()
showPasswordCheck = tk.Checkbutton(loginFrame, text="Show Password", variable=showPasswordVar, command=togglePasswordVisibility)
showPasswordCheck.grid(row=2, columnspan=2)

# Buttons for login and switching to account creation
loginButton = tk.Button(loginFrame, text="Login", command=login)
loginButton.grid(row=3, column=0, pady=10)

createAccountSwitchButton = tk.Button(loginFrame, text="Create New Account", command=switchToCreateAccount)
createAccountSwitchButton.grid(row=3, column=1)

# Create Account Frame
createFrame = tk.Frame(root)

tk.Label(createFrame, text="New Username:").grid(row=0, column=0, pady=10)
usernameEntryCreate = tk.Entry(createFrame)
usernameEntryCreate.grid(row=0, column=1)

tk.Label(createFrame, text="New Password:").grid(row=1, column=0, pady=10)
passwordEntryCreate = tk.Entry(createFrame, show="*")
passwordEntryCreate.grid(row=1, column=1)

# Checkbox to show or hide password in create account window
showPasswordCheckCreate = tk.Checkbutton(createFrame, text="Show Password", variable=showPasswordVar, command=togglePasswordVisibility)
showPasswordCheckCreate.grid(row=2, columnspan=2)

# Buttons for creating account and switching back to login
createAccountButton = tk.Button(createFrame, text="Create Account", command=createAccount)
createAccountButton.grid(row=3, column=0, pady=10)

backToLoginButton = tk.Button(createFrame, text="Back to Login", command=switchToLogin)
backToLoginButton.grid(row=3, column=1)

# Show login frame by default
loginFrame.pack()

# Run the application
root.mainloop()
