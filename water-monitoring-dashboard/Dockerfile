FROM python:3.10-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy dashboard application files
COPY . .

EXPOSE 5050

ENV PORT=5050
ENV PYTHONUNBUFFERED=1

CMD ["python", "app.py"]
