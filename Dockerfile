FROM python:3.12-alpine
RUN apk upgrade --no-cache
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py test_app.py ./
USER nobody
EXPOSE 8080
CMD ["python", "-u", "app.py"]
