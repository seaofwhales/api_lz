import sys
import logging

# Логгер
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[
        logging.FileHandler("logs.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ])

logger = logging.getLogger("app")

uvicorn_access = logging.getLogger("uvicorn.access")
uvicorn_access.handlers = logger.handlers
uvicorn_access.setLevel(logging.INFO)

uvicorn_error = logging.getLogger("uvicorn.error")
uvicorn_error.handlers = logger.handlers
uvicorn_error.setLevel(logging.INFO)