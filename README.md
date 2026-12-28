# Study-hub
A web app to organise study notes by subject, built with Python (Flask) and MySQL.

Features
Add, rename, recolour and delete subjects
Every note belongs to one subject
Attach files: PDF, text, source code, Office files, images and zip (up to 10 MB)
Text is extracted from PDFs automatically
Project structure
app/ - Flask server and database settings
database/ - SQL scripts
templates/ - web page
uploads/ - attached files
Setup
Run database/schema.sql in MySQL Workbench or the MySQL command line.
Set your MySQL password in an environment variable.
Windows (Command Prompt): set STUDYHUB_DB_PASSWORD=yourpassword
Mac/Linux: export STUDYHUB_DB_PASSWORD=yourpassword
Install the packages and start the server:
cd app
pip install -r requirements.txt
python server.py
Open http://127.0.0.1:5000

Upgrading from an older version? See README.txt.

Note

This is set up for local use. Before putting it online, set STUDYHUB_DEBUG=0 and a strong STUDYHUB_SECRET_KEY.
