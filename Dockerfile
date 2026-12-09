FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && echo 'hangar:x:10001:10001:Hangar:/data:/usr/sbin/nologin' >> /etc/passwd \
 && echo 'hangar:x:10001:' >> /etc/group
COPY app ./app
# Handed to other machines when you install the agent from the setup assistant
COPY Dockerfile docker-compose.agent.yml ./
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MODE=dashboard PORT=8080
EXPOSE 8080
# app/run.py prepares /data and then drops root (runs as user "hangar", uid 10001). MODE=helper stays root.
CMD ["python", "-m", "app.run"]
