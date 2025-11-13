# Website Uptime Monitor

A Flask-based web interface for monitoring a website's availability over a configurable window. The app keeps track of success/failure counts, displays progress in real time, and renders results with charts.

## Features

- Input any website URL to monitor
- Real-time monitoring for a configurable duration
- Calculates uptime percentage
- Modern, responsive UI with progress feedback and charts
- JSON endpoints for aggregate and detailed results

## Requirements

- Python 3.7 or higher
- System dependencies listed in `requirements.txt`

## Installation (Development)

1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```
2. Install the Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy the environment template and update the values:
   ```bash
   cp .env.example .env      # Windows PowerShell: copy .env.example .env
   ```
   - Set `FLASK_SECRET_KEY` to a strong random string.
   - Adjust `REQUEST_TIMEOUT` (seconds) to suit your environment.
   - Leave `FLASK_DEBUG` set to `false` for production; switch to `true` only when debugging locally.

## Running the Application (Development)

By default, debug mode is disabled. To run the development server locally with debug behaviour enabled:

```bash
FLASK_DEBUG=true python app.py
```

The UI will be available at `http://127.0.0.1:5000` unless you override the host/port via environment variables.

## Configuration

The application reads its configuration from environment variables (a `.env` file is supported through `python-dotenv`).

| Variable | Description | Default |
| --- | --- | --- |
| `FLASK_SECRET_KEY` | Secret key used by Flask for session management. **Required for production.** | _unset_ |
| `REQUEST_TIMEOUT` | Timeout in seconds for each outbound HTTP check. | `5` |
| `FLASK_DEBUG` | Enables Flask debug tooling when set to a truthy value (`true`, `1`, `yes`). | `false` |
| `FLASK_RUN_HOST` | Optional override for the built-in development server host. | `127.0.0.1` |
| `FLASK_RUN_PORT` | Optional override for the built-in development server port. | `5000` |

## Production Deployment

The repository ships with a production-ready WSGI entrypoint at `wsgi.py`. Use a WSGI server such as Gunicorn (Linux/macOS) or Waitress (Windows) for deployment.

### Linux / macOS (Gunicorn)

1. Create and activate a virtual environment.
2. Install dependencies and Gunicorn:
   ```bash
   pip install -r requirements.txt
   pip install gunicorn
   ```
3. Copy `.env.example` to `.env` and populate the required values (especially `FLASK_SECRET_KEY`). Ensure `FLASK_DEBUG=false`.
4. Start the service:
   ```bash
   gunicorn --bind 0.0.0.0:8000 wsgi:app
   ```

For a persistent deployment consider running Gunicorn under a process manager such as `systemd` or `supervisord` and placing it behind a reverse proxy (e.g., Nginx).

### Windows (Waitress)

1. Create and activate a virtual environment.
2. Install dependencies (Waitress is bundled in `requirements.txt`).
3. Copy `.env.example` to `.env`, set `FLASK_SECRET_KEY`, confirm `FLASK_DEBUG=false`, and adjust any optional settings.
4. Start the service:
   ```bat
   waitress-serve --listen=0.0.0.0:8000 wsgi:app
   ```
   The included `start_app.bat` script automates these steps and opens the browser for you. Use `stop_app.bat` to terminate the running instance.

### Docker (Optional)

A Dockerfile is provided for container-based deployments:

```bash
docker build -t uptime-monitor .
docker run --env-file .env -p 8000:8000 uptime-monitor
```

Update `.env` with production-ready values before running the container. The container image serves the app via Gunicorn on port 8000.

## Usage

1. Open the application in your browser.
2. Enter a website URL (e.g., `https://example.com`).
3. Choose the monitoring duration (minutes) and request frequency (milliseconds).
4. Click **Start Monitoring** to begin real-time checks.
5. Review the summary statistics and detailed charts once monitoring completes.

## Notes

- Successful checks are counted when the monitored URL returns a `200 OK` response.
- The request timeout is configurable; tune it to balance responsiveness and tolerance for slower endpoints.
- Results are available through REST endpoints at `/results` and `/detailed_results` for integrations.
