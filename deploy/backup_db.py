"""Bezpečná kopie databáze i za běhu webu: python3 backup_db.py CÍL"""
import os
import sqlite3
import sys

source = "/srv/blesak/data/db.sqlite3"
target = sys.argv[1]
os.umask(0o077)
with sqlite3.connect(f"file:{source}?mode=ro", uri=True) as db, sqlite3.connect(target) as copy:
    db.backup(copy)
