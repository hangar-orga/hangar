FROM python:3.15-slim@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.txt \
 && echo 'hangar:x:10001:10001:Hangar:/data:/usr/sbin/nologin' >> /etc/passwd \
 && echo 'hangar:x:10001:' >> /etc/group
COPY app ./app
# Handed to other machines when you install the agent from the setup assistant
COPY Dockerfile docker-compose.agent.yml ./
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MODE=dashboard PORT=8080
EXPOSE 8080
# app/run.py prepares /data and then drops root (runs as user "hangar", uid 10001). MODE=helper stays root.
CMD ["python", "-m", "app.run"]
