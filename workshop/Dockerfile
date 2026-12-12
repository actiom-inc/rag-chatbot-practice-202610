FROM python:3.11-slim-bookworm AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 1000 workshop
WORKDIR /lab

# 受講者が編集するコードは Compose で読み取り専用マウントする。
FROM base AS mcp
RUN pip install --no-cache-dir mcp==1.29.0 httpx==0.28.1
ENV PYTHONPATH=/lab
USER workshop
CMD ["python", "server.py"]

FROM base AS rag
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir /models && chown workshop:workshop /models
ENV HF_HOME=/models HF_HUB_DISABLE_XET=1 OMP_NUM_THREADS=2 ANONYMIZED_TELEMETRY=false
# CPU 版を先に入れて、GPU 用の依存ライブラリをダウンロードしない。
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.10.0 \
    && pip install --no-cache-dir chromadb==1.5.9 sentence-transformers==5.7.0 transformers==4.57.6 \
        python-dotenv fastapi==0.141.1 uvicorn==0.56.0 httpx==0.28.1
COPY practice/ /lab/practice/
COPY samples/01_ai_training.txt samples/02_remote_work.txt samples/03_helpdesk.txt samples/04_travel_policy.txt /lab/samples/
COPY workshop/rag_api.py workshop/employee_api.py /lab/workshop/
COPY workshop/tests/ /lab/workshop/tests/
USER workshop
CMD ["python", "-m", "uvicorn", "workshop.rag_api:app", "--host", "0.0.0.0", "--port", "8000"]
