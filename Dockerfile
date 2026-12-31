FROM python:3.14-alpine

WORKDIR /opt/runeclanbot

# Installed before the bot's code is copied, so that changing the code doesn't reinstall the packages.
COPY requirements.txt .
RUN python3 -m pip install --no-cache-dir -r requirements.txt

COPY runeclanbot .

# Start bot
CMD ["python3", "-u", "./runeclanbot.py"]
