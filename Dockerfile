FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir flask requests python-dotenv gunicorn flask-cors
EXPOSE 7860
CMD ["gunicorn", "-b", "0.0.0.0:7860", "--timeout", "180", "app:app"]
