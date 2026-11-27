FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py db.py fuel_api.py fuel_providers.py weather_api.py i18n.py geo_commands.py terremoto.py moon.py ./
COPY fuel/ ./fuel/
COPY handlers/ ./handlers/
COPY geo/ ./geo/

CMD ["python", "bot.py"]
