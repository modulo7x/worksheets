#!/bin/sh
# Start the worksheet app on Linux or macOS.
cd "$(dirname "$0")" || exit 1

if [ ! -x .venv/bin/python ]; then
    echo "Setting up a virtual environment..."
    python3 -m venv .venv || {
        echo "Could not create a virtual environment. Is Python 3 installed (including the venv module)?"
        exit 1
    }
fi

.venv/bin/python -m pip install -q -r requirements.txt || {
    echo "Failed to install the requirements."
    exit 1
}

echo "Starting the worksheet app at http://127.0.0.1:5000 - press Ctrl+C to stop."
exec .venv/bin/python app.py
