# Website Uptime Monitor

A web application that monitors a website's uptime for 10 minutes (or a user-defined duration) and calculates the average uptime percentage through a modern, responsive UI.

## Features

- Input any website URL to monitor
- Real-time monitoring with configurable duration and frequency
- Calculates uptime percentage and displays summary statistics
- Progress bar showing monitoring status
- Historical run selector with a detailed uptime chart

## Quick Start (Recommended)

Launch scripts are provided for macOS/Linux and Windows. They create/activate a virtual environment, ensure dependencies are installed, start the Flask server via the CLI, and open your default browser to the UI.

### macOS / Linux

```bash
./start_app.sh
```

If the script is not yet executable, run `chmod +x start_app.sh` once, then rerun the command above.

### Windows

Double-click `start_app.bat` (or run `start_app.bat` from Command Prompt/PowerShell).

### Customising the server

Both launch scripts honour existing environment variables and load an optional `.env` file in the project root. To change the host or port:

- **macOS / Linux**
  ```bash
  export FLASK_RUN_PORT=5050
  ./start_app.sh
  ```
- **Windows (Command Prompt)**
  ```cmd
  set FLASK_RUN_PORT=5050
  start_app.bat
  ```

The browser will open automatically once the server reports ready. Leave the launch script window open while testing and press `Ctrl+C` in that window to stop the server.

## Manual Setup (Alternative)

If you prefer to run the app manually:

1. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
2. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the Flask application via the Flask CLI:
   ```bash
   python -m flask --app app run
   ```
4. Open your web browser and navigate to `http://localhost:5000` (or the host/port you configured).

## Usage

1. Enter a website URL in the input field (e.g., example.com).
2. Adjust the duration (minutes) and frequency (milliseconds) as needed.
3. Click **Start Monitoring** and observe the progress bar while checks run.
4. Review the summary statistics and uptime chart once monitoring completes.
5. Use the history selector to revisit results for previously monitored URLs.

## Configuration

- Create a `.env` file in the project root to persist Flask environment variables, e.g.:
  ```env
  FLASK_RUN_HOST=127.0.0.1
  FLASK_RUN_PORT=5000
  FLASK_DEBUG=0
  ```
- The application uses `python-dotenv` to load the `.env` file automatically at startup.

## User Acceptance Testing

A detailed, step-by-step guide for launching the UI and validating the critical monitoring scenarios is available in [docs/UAT.md](docs/UAT.md). Follow the checklist there to perform a complete UAT pass.

## Notes

- The application checks the website every 30 seconds by default (configurable via the UI).
- A successful check is counted when the website returns a 200 status code.
- Results are stored in memory; restart the server to reset history.
