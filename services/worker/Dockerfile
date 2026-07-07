FROM python:3.12-slim
WORKDIR /app
COPY services/worker/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY services/worker ./services/worker
COPY storage ./storage
CMD ["python", "services/worker/app/main.py", "--run-once"]

