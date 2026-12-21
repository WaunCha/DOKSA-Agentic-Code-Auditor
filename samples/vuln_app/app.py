"""Tiny intentionally vulnerable Flask app used as the first test target.

Each route is labeled so we can score the auditor later:
  VULN = real, exploitable issue
  SAFE = looks dangerous to a naive scanner, but is not exploitable (false-positive trap)
"""
import os
import shlex
import sqlite3
import subprocess

from flask import Flask, request, send_file

app = Flask(__name__)
DB = "users.db"
UPLOAD_DIR = "/srv/uploads"


def get_db():
    return sqlite3.connect(DB)


# VULN: SQL injection (user input concatenated into the query)
@app.route("/user")
def get_user():
    user_id = request.args.get("id")
    query = "SELECT name FROM users WHERE id = " + user_id
    cur = get_db().cursor()
    cur.execute(query)
    return str(cur.fetchall())


# SAFE: parameterized query, input never touches the SQL string
@app.route("/user_safe")
def get_user_safe():
    user_id = request.args.get("id")
    cur = get_db().cursor()
    cur.execute("SELECT name FROM users WHERE id = ?", (user_id,))
    return str(cur.fetchall())


# VULN: command injection through a helper function (flow crosses a function boundary)
def ping_host(host):
    return os.system("ping -c 1 " + host)


@app.route("/ping")
def ping():
    host = request.args.get("host")
    return str(ping_host(host))


# SAFE: input is quoted and passed without a shell
@app.route("/ping_safe")
def ping_safe():
    host = request.args.get("host")
    return subprocess.run(["ping", "-c", "1", shlex.quote(host)], capture_output=True).stdout


# VULN: path traversal (?file=../../etc/passwd)
@app.route("/download")
def download():
    name = request.args.get("file")
    return send_file(os.path.join(UPLOAD_DIR, name))


# SAFE-ish: basename strips directories, so traversal is blocked
@app.route("/download_safe")
def download_safe():
    name = os.path.basename(request.args.get("file"))
    return send_file(os.path.join(UPLOAD_DIR, name))
