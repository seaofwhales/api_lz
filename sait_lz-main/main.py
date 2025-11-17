# main.py
import time
import uuid
import hashlib
import pandas as pd
from datetime import datetime, timedelta
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from logics.logger import logger
from logics.settings import USERS, SESSION_TTL, sessions, white_urls

app = FastAPI()
templates = Jinja2Templates(directory="templates")

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = round(time.time() - start_time, 3)
    logger.info(f"{request.client.host} - {request.method} {request.url.path} - {response.status_code} ({duration}s)")
    return response

@app.middleware("http")
async def check_session(request: Request, call_next):
    if request.url.path.startswith("/static") or request.url.path in white_urls:
        return await call_next(request)

    session_id = request.cookies.get("session_id")
    if session_id not in sessions:
        return RedirectResponse(url="/")

    last_session_time = sessions[session_id]
    if datetime.now() - last_session_time > SESSION_TTL:
        del sessions[session_id]
        logger.info(f"Сессия {session_id} истекла из-за бездействия.")
        return RedirectResponse(url="/")

    sessions[session_id] = datetime.now()
    logger.info(f"Сессия {session_id} обновлена ({request.url.path})")
    return await call_next(request)

@app.get("/", response_class=HTMLResponse)
@app.get("/login", response_class=HTMLResponse)
def get_login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    logger.info(f"Попытка входа пользователя {username} с IP {request.client.host}")
    hex_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()

    try:
        users = pd.read_csv(USERS)
        user_row = users[users['users'] == username]

        if not user_row.empty:
            if str(user_row.iloc[0, 1]) == hex_hash:
                session_id = str(uuid.uuid4())
                sessions[session_id] = datetime.now()
                role = str(user_row.iloc[0, 2])

                response = RedirectResponse(
                    url="/home/admin" if role == "admin" else "/home/user",
                    status_code=302
                )
                response.set_cookie(key="session_id", value=session_id)
                response.set_cookie(key="username", value=username)
                response.set_cookie(key="role", value=role)

                logger.info(f"Пользователь {username} успешно вошёл (session_id={session_id}, role={role})")
                return response
            else:
                error_msg = "Неверный пароль"
                logger.warning(f"{error_msg} — {username}")
                return templates.TemplateResponse("login.html", {"request": request, "error": error_msg})
        else:
            error_msg = "Неверный логин"
            logger.warning(f"{error_msg} — {username}")
            return templates.TemplateResponse("login.html", {"request": request, "error": error_msg})

    except Exception as e:
        logger.error(f"Ошибка при входе: {e}")
        return RedirectResponse(url="/", status_code=302)

@app.get("/logout", response_class=HTMLResponse)
def logout(request: Request):
    session_id = request.cookies.get("session_id")
    if session_id in sessions:
        del sessions[session_id]
        logger.info(f"Пользователь вышел из системы (session_id={session_id})")
    return templates.TemplateResponse("login.html", {"request": request, "message": "Сессия завершена"})

@app.get("/home/admin", response_class=HTMLResponse)
def get_admin_page(request: Request):
    role = request.cookies.get("role")
    if role != "admin":
        logger.warning(f"Пользователь {request.cookies.get('username')} пытался попасть в админку без прав")
        return templates.TemplateResponse("404.html", {"request": request}, status_code=403)
    return templates.TemplateResponse("register.html", {"request": request})

@app.get("/home/user", response_class=HTMLResponse)
def get_user_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.get("/404", response_class=HTMLResponse)
def error_404_page(request: Request):
    return templates.TemplateResponse("404.html", {"request": request})

@app.get("/403", response_class=HTMLResponse)
def error_403_page(request: Request):
    return templates.TemplateResponse("404.html", {"request": request})

@app.exception_handler(404)
def not_found_page(request: Request, exc):
    session_id = request.cookies.get("session_id")
    if session_id in sessions:
        return RedirectResponse(url="/404")
    return RedirectResponse(url="/")
