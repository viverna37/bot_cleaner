
FROM python:3.11
WORKDIR /app
COPY bot.py /app/
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
CMD ["python", "bot.py"]