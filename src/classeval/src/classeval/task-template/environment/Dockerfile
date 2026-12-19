FROM python:3.11.13-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1
ENV NLTK_DATA=/opt/nltk_data
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY install_nltk_data.py nltk_resources.json /tmp/
RUN python /tmp/install_nltk_data.py /tmp/nltk_resources.json /opt/nltk_data
WORKDIR /app
COPY solution.py /app/solution.py
COPY DATA_LICENSE.txt /app/DATA_LICENSE.txt
