FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy bot files
COPY bot.py .
COPY config.json .

# Create gif folder (mount volume for persistent storage)
RUN mkdir -p gif

CMD ["python", "-u", "bot.py"]