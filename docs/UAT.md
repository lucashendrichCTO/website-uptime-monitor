# User Acceptance Testing Guide

This guide walks through the exact steps to launch the Website Uptime Monitor UI and verify that the key monitoring journeys function as expected. Follow the sections below in order so the environment is ready before testing begins.

## Prerequisites

- Python 3.9 or newer available on your PATH (`python --version` or `python3 --version`).
- Git (for cloning the repository, if applicable).
- A modern web browser such as Chrome, Edge, Firefox, or Safari.
- Internet connectivity to reach the sites you plan to monitor.

> **Tip:** If you need to customise the Flask server host, port, or debugging behaviour, you can set standard Flask environment variables (`FLASK_RUN_HOST`, `FLASK_RUN_PORT`, `FLASK_DEBUG`, etc.). Both launch scripts load an optional `.env` file in the project root and honour environment variables already present in the shell.

## 1. Retrieve the Codebase

1. Clone the repository (or pull the latest changes) onto the test machine.
   ```bash
   git clone <repository-url>
   cd website-uptime-monitor
   ```
2. (Optional) Create a `.env` file in the project root if you need to set configuration values:
   ```bash
   FLASK_RUN_HOST=127.0.0.1
   FLASK_RUN_PORT=5000
   FLASK_DEBUG=0
   ```

## 2. Launch the Application

Use the platform-appropriate launch script. The scripts automatically create/activate a virtual environment, install dependencies, start the Flask server via the Flask CLI, and open the UI in your default browser.

### macOS / Linux

```bash
./start_app.sh
```

If the script is not executable the first time, run `chmod +x start_app.sh` once, then re-run the command above.

### Windows

Double-click `start_app.bat` in File Explorer or run it from Command Prompt/PowerShell:

```cmd
start_app.bat
```

### Customising the host or port

Set environment variables before running the script or add them to `.env`:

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

The scripts will open the browser to the configured address once the server is ready.

### Stopping the server

Leave the script window open while running tests. Press `Ctrl+C` in that window (or close the server console on Windows) when you are finished.

## 3. Test Scenarios

Work through the scenarios below to validate the end-to-end user experience. Mark each scenario as pass/fail and capture notes or screenshots for any failures.

1. **Landing page loads**
   - The browser opens automatically to the monitor homepage.
   - The form displays fields for URL, Duration (minutes), and Frequency (milliseconds), along with the Start Monitoring button.

2. **Successful monitoring run**
   - Enter a reachable site (e.g., `https://example.com`).
   - Use the default duration and frequency and click **Start Monitoring**.
   - Confirm the progress indicator updates while checks are running.
   - After completion, verify the summary card shows uptime percentage, total checks, and successful checks.

3. **Detailed results chart**
   - After a successful run, ensure the chart populates with the timeline of up/down checks.
   - Hover over chart points to confirm timestamps align with the run duration.

4. **Historical results retrieval**
   - Trigger a second monitoring run for a different domain.
   - Use the "History" dropdown to switch between monitored URLs and confirm the summary and chart refresh accordingly.

5. **Validation errors**
   - Attempt to start monitoring without entering a URL and ensure a validation message is shown.
   - Enter a negative duration or a frequency outside the allowed range to confirm validation prevents the run.

6. **Resilience to slow/unreachable sites**
   - Monitor a non-responsive or deliberately invalid domain (e.g., `https://invalid.example.test`).
   - Confirm the run completes with an uptime close to 0% and that failures are reflected in the chart.

7. **API endpoints (optional)**
   - While the server is running, navigate to `http://<host>:<port>/results?url=<monitored-url>` and `http://<host>:<port>/detailed_results?url=<monitored-url>`.
   - Verify JSON responses match the data shown in the UI.

## 4. UAT Sign-off

- Document any defects encountered and add reproduction steps.
- Capture the versions used (Python version, browser, operating system).
- Once all scenarios pass, sign off the UAT checklist or hand it over to the project owner for review.
