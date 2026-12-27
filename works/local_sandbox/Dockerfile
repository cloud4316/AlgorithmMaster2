# Build OFFLINE in an approved dedicated VM only. BASE_IMAGE must be local and pinned.
# The audited base already has /usr/bin/python3, gcc, g++, javac, java, node.
ARG BASE_IMAGE
FROM ${BASE_IMAGE}
USER root
COPY protocol.py /opt/am-runner/protocol.py
COPY image_entrypoint.py /opt/am-runner/entrypoint.py
# Strip UTF-8 BOM from files created by Windows shell before building; shebang must start at byte 0.
RUN /usr/bin/python3 -c "from pathlib import Path; p=Path('/opt/am-runner/entrypoint.py'); p.write_bytes(p.read_bytes().removeprefix(bytes([239,187,191])))" && chmod 0555 /opt/am-runner/entrypoint.py && chmod 0444 /opt/am-runner/protocol.py
ENV PATH=/usr/bin:/bin LANG=C.UTF-8 HOME=/work TMPDIR=/tmp PYTHONIOENCODING=utf-8
LABEL org.algorithmmaster.protocol="1"
USER 65532:65532
WORKDIR /work
ENTRYPOINT ["/opt/am-runner/entrypoint.py"]
CMD ["--protocol-v1"]
