FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
USER user
ENV PATH=/home/user/.local/bin:$PATH \
    WHISPER_MODEL=base
WORKDIR /home/user/app
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download the Whisper model so the first request is fast. Kept BEFORE "COPY . ." so editing app code does not repeat it.
# - If a Space secret named HF_TOKEN exists (use a READ-ONLY token), the download is authenticated (higher rate limits).
# - This step never fails the build: if the download is rate-limited, the model downloads on first use instead.
RUN --mount=type=secret,id=HF_TOKEN,mode=0444,required=false \
    ( if [ -f /run/secrets/HF_TOKEN ]; then export HF_TOKEN="$(cat /run/secrets/HF_TOKEN)"; fi; \
      python -c "from faster_whisper import WhisperModel; WhisperModel('${WHISPER_MODEL}', device='cpu', compute_type='int8')" ) \
    || echo "Model pre-download skipped; it will download on first use."

COPY --chown=user . .
EXPOSE 7860
CMD ["bash", "start.sh"]

