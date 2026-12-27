# Pinned environment used for every result in the paper.
#   docker build -t g15-py .
#   docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v "$PWD":/work -w /work g15-py sh experiments/reproduce.sh
FROM python:3.12-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends git gcc g++ >/dev/null && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
WORKDIR /work
