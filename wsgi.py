import os

from app import DEBUG_MODE, app

application = app

if __name__ == "__main__":
    host = os.getenv("FLASK_RUN_HOST", "0.0.0.0")
    try:
        port = int(os.getenv("FLASK_RUN_PORT", "8000"))
    except ValueError:
        port = 8000
    application.run(host=host, port=port, debug=DEBUG_MODE)
