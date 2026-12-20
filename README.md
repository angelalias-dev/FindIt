
# Find It! 🔎

### Every lost thing has a story.

Find It! is a campus lost-and-found platform designed to help students report missing belongings, discover found items and reconnect belongings with their owners.


## 📸 Homepage Preview

![Find It! Homepage](screenshots/homepage.png)


## ✨ Features

- Report lost belongings.
- Report found belongings.
- Browse approved reports.
- Search and filter items by category and type.
- View individual item details.
- Submit possible-match requests.
- Admin approval and moderation.
- Private reporter and claimant contact information.

## 🛠️ Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Flask-WTF
- Flask-Limiter

## 📁 Project Structure

```text
FindIt/
├── app.py
├── database.py
├── requirements.txt
├── .gitignore
├── templates/
├── static/
│   ├── css/
│   ├── js/
│   └── uploads/
└── instance/
```

## 🚀 Run Locally

Clone the repository:

```bash
git clone https://github.com/angelalias-dev/FindIt.git
cd FindIt
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure environment variables in PowerShell:

```powershell
$env:FINDIT_ADMIN_USERNAME = "admin"
$env:FINDIT_ADMIN_PASSWORD = "your-password"
$env:FINDIT_SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
```

Initialize the database:

```bash
python database.py
```

Start the application:

```bash
python app.py
```

Visit:

http://127.0.0.1:5000/

## 🔐 Privacy

Reporter and claimant contact information is not displayed on public item listings. It is available through the administrator interface.

## 💡 Project Purpose

Find It! aims to make campus lost-and-found reporting easier, more accessible and more organised.

---

Made for the campus community ♡
