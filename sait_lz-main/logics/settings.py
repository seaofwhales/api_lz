# Подключение всех статических файлов, шаблонов,
# инициализация веб-приложения, описание глобальных переменных
import hashlib
from fastapi import FastAPI
from datetime import timedelta
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates


app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")
USERS = "users.csv"
SESSION_TTL = timedelta(seconds=180)
sessions = {}
white_urls = ["/", "/login", "/logout"]
hasher = hashlib.sha256()
