FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 g++ default-jdk-headless nodejs && rm -rf /var/lib/apt/lists/*
COPY worker.py /worker.py
ENV LANG=C.UTF-8
USER 65534:65534
WORKDIR /tmp
ENTRYPOINT ["/usr/bin/python3","-I","-B","/worker.py"]
