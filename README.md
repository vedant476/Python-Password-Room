# Python Password Room

**Python Password Room** is a private, local password manager and password generator written in Python. It has a clean Streamlit interface and encrypts saved credentials with a password that only you know.

The application uses SQLite to store encrypted data on your computer. It does not send passwords or vault information to a server.

> [!WARNING]
> This project is for learning and personal use. It has not been professionally audited and should not replace a security-reviewed password manager for important accounts.

## Features

- Create a new encrypted vault
- Unlock and lock the vault
- Generate passwords with 8 to 64 characters
- Choose lowercase letters, uppercase letters, numbers, and symbols
- Exclude ambiguous characters such as `O`, `0`, `l`, and `1`
- See estimated password entropy and strength
- Copy generated passwords with one click
- Save website, username, password, and notes
- Search, edit, and delete saved entries
- Automatically lock after five minutes of inactivity
- Store the database in a custom location

## Interface

Python Password Room includes three main sections:

| Section | Purpose |
|---|---|
| **Generator** | Create secure passwords and estimate their strength |
| **Add entry** | Save a website, username, password, and notes |
| **Vault** | Search, open, edit, or delete saved entries |

The vault unlock screen appears before any saved entries can be accessed.

## Security

The application follows this local encryption process:

1. A random 16-byte salt is generated when the vault is created.
2. Scrypt derives a 32-byte key from the master password and salt.
3. Fernet is used to encrypt and authenticate vault data.
4. Credential entries are encrypted as JSON blobs before SQLite stores them.
5. The master password is not saved.
6. The decrypted Fernet key remains in memory only while the vault is unlocked.

### Important security limitations

- Use a strong, unique master password with at least 12 characters.
- There is no password recovery process.
- If you forget the master password, encrypted entries cannot be recovered.
- Do not store the database or master password in a public location.
- Keep regular backups of the database and use trusted devices only.
- Decrypted information exists in memory while the vault is open.

## Requirements

- Python 3.10 or newer
- `pip`
- A modern web browser
- Windows, macOS, or Linux

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/python-password-room.git
cd python-password-room
```

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Create a virtual environment

#### Windows

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

#### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Running the Application

Start the app from the project directory:

```bash
streamlit run app.py
```

Streamlit will print a local address such as:

```text
http://localhost:8501
```

Open that address in your browser.

## First-Time Setup

1. Open the application in your browser.
2. Enter a master password with at least 12 characters.
3. Confirm the master password.
4. Select **Create vault**.
5. Add your first credential from the **Add entry** page.

Choose a master password that you can remember but that cannot be easily guessed. There is no reset or recovery option.

## Using Python Password Room

### Generate a password

1. Open **Generator**.
2. Adjust the password length.
3. Enable or disable character types.
4. Optionally enable **Skip look-alikes**.
5. Copy the password or send it to the add-entry page.

### Add an entry

1. Open **Add entry**.
2. Enter the website or application name.
3. Enter a username or email address.
4. Enter a password.
5. Add optional notes.
6. Select **Save to vault**.

### Find or edit an entry

1. Open **Vault**.
2. Search by website or username.
3. Select **Open**.
4. Use **Edit** or **Delete** as needed.

The vault locks after five minutes of inactivity or whenever you select **Lock vault**. Because Streamlit does not run continuously between interactions, inactivity is checked when the app receives the next action.

## Database Location

By default, Python Password Room stores data in `vault.db` in the current working directory.

### Windows PowerShell

```powershell
$env:PYTHON_PASSWORD_ROOM_DB="D:\data\python-password-room.db"
streamlit run app.py
```

### macOS

```bash
export PYTHON_PASSWORD_ROOM_DB="$HOME/.python-password-room/vault.db"
streamlit run app.py
```

### Linux

```bash
export PYTHON_PASSWORD_ROOM_DB="$HOME/.python-password-room/vault.db"
streamlit run app.py
```

The legacy `VAULTPY_DB` environment variable remains supported for existing installations.

The parent directory must exist, and the database should be backed up regularly. Backups do not remove the need for the correct master password.

## Project Structure

```text
.
├── app.py          # Streamlit application and page navigation
├── generator.py    # Password generation and entropy estimation
├── ui.py           # Interface styles and password card
├── vault.py        # Encryption and SQLite operations
├── README.md
├── requirements.txt
├── vault.db        # Local database, created after the app starts
└── static/
    ├── fonts and SVG branding assets
```

## Dependencies

The project uses:

- [`Streamlit`](https://streamlit.io/) `>=1.68`
- [`cryptography`](https://cryptography.io/) `>=42.0`

## Development

No separate build step is required.

Run the application in development mode with:

```bash
streamlit run app.py
```

To check that the Python files compile:

```bash
python -m compileall app.py generator.py ui.py vault.py
```

## Data and Backup Notes

- Keep `vault.db` private.
- Do not upload the database to public repositories or shared folders.
- Back up the database before changing or reinstalling the application.
- Backups cannot be opened without the master password.
- Deleting `vault.db` permanently removes all saved vault entries.

## Contributing

Contributions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make and test your changes.
4. Open a pull request with a clear description.

Before submitting changes, verify that the app starts, the vault can be created and unlocked, and password generation and entry management still work.

## License

No license is currently included. Add a `LICENSE` file before redistributing or allowing others to use this project.
