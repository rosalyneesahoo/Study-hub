<div align="center">

# 📚 Study Hub

**A cozy little home for your study notes** ✨

![Python](https://img.shields.io/badge/Python-ffd6e0?style=flat-square&logo=python&logoColor=333)
![Flask](https://img.shields.io/badge/Flask-e2d6ff?style=flat-square&logo=flask&logoColor=333)
![MySQL](https://img.shields.io/badge/MySQL-d6ecff?style=flat-square&logo=mysql&logoColor=333)

</div>

---

## 🌸 What it does

- 🗂️ **Your own subjects**: add, rename, recolour and delete them
- 📝 **Notes** with topics, tags and priority levels
- ⭐ **Star** the important ones
- 🔍 **Search** across titles, topics, content, tags and subjects
- 📎 **Attach files** up to 10 MB, with auto text extraction from PDFs, text and code
- 🌙 **Dark mode** that follows your system
- 🎨 A tiny **graffiti "Saved!"** celebration

## 🚀 Getting started

You’ll need **Python 3** and **MySQL**.

```bash
# 1. clone
git clone https://github.com/rosalyneesahoo/study-hub.git
cd study-hub

# 2. create the database
mysql -u root -p -e "source database/schema.sql"

# 3. install dependencies
pip install -r app/requirements.txt

# 4. set your MySQL password
export STUDYHUB_DB_PASSWORD=yourpassword        # Mac / Linux
set STUDYHUB_DB_PASSWORD=yourpassword           # Windows (cmd)
$env:STUDYHUB_DB_PASSWORD="yourpassword"        # Windows (PowerShell)

# 5. run
python app/server.py
```

Then open **http://127.0.0.1:5000** 💻

> Upgrading from v1/v2? Back up your database, then run `database/migrate_v2_to_v3.sql` **once** instead of `schema.sql`.

## 🌿 Project structure

```
study-hub/
├── app/          # Flask server & DB config
├── database/     # schema & migration
├── templates/    # the UI
└── uploads/      # your attachments
```

## 🔒 A small note

Study Hub is built for **local use**. Before putting it online, add login and CSRF protection, restrict risky uploads, set `STUDYHUB_DEBUG=0` and use a strong `STUDYHUB_SECRET_KEY`.

---

<div align="center">

Made with 💗 by [Niharika Mutha R](https://github.com/niharikamutha) & [Rosalynee Sahoo](https://github.com/rosalyneesahoo)

</div>

