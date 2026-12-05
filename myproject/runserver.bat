@echo off
echo ========================================================
echo   Starting TaskFlow Pro Development Server...
echo   Open in browser: http://127.0.0.1:8000/
echo ========================================================
"C:\Users\HP\AppData\Local\Python\bin\python.exe" "%~dp0manage.py" runserver 127.0.0.1:8000
