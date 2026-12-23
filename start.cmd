@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
if not exist .venv\Scripts\python.exe exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
if not exist model.json .venv\Scripts\python.exe train.py
if not exist model.json exit /b 1
.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
