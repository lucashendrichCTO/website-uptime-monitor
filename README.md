# Website Uptime Monitor

A web application that monitors a website's uptime for a fixed duration and reports the average uptime percentage alongside detailed check history.

## Features

- Input any website URL to monitor
- Configurable monitoring duration and frequency
- Calculates uptime percentage
- Modern, responsive UI
- Progress bar showing monitoring status

## Requirements

- Python 3.7 or higher
- Flask
- Requests
- python-dotenv

## Installation

1. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

Application defaults are centralised in `uptime_monitor/config.py` and can be overridden via environment variables or a `.env` file. Supported options include:

| Variable | Description | Default |
| --- | --- | --- |
| `FLASK_DEBUG` | Enable Flask debug mode | `false` |
| `REQUEST_TIMEOUT` | Request timeout (seconds) for each website check | `0.1` |
| `RESULT_RETENTION_LIMIT` | Maximum number of detailed check results retained per run (`0` = unlimited) | `0` |
| `MIN_DURATION_MINUTES` | Minimum monitoring duration available to users | `1` |
| `MAX_DURATION_MINUTES` | Maximum monitoring duration available to users | `60` |
| `MIN_FREQUENCY_MS` | Minimum interval between checks (milliseconds) | `10` |
| `MAX_FREQUENCY_MS` | Maximum interval between checks (milliseconds) | `10000` |

Create a `.env` file in the project root if you want to customise any of these values.

## Running the Application

1. Make sure you're in the project directory and your virtual environment is active (if used).
2. Start the Flask application:
   ```bash
   python app.py
   ```
   Alternatively, you can use the Flask CLI:
   ```bash
   flask --app uptime_monitor run
   ```
3. Open your web browser and navigate to `http://localhost:5000`.

## Usage

1. Enter a website URL in the input field (e.g., example.com)
2. Select the desired monitoring duration and frequency
3. Click "Start Monitoring"
4. Watch the progress indicator and review results once monitoring completes

## Notes

- The application checks the website at the frequency you configure in the UI
- A successful check is counted when the website returns a 200 status code
- Monitoring runs for the duration you provide
- Results are available immediately after monitoring starts and update as data is collected
