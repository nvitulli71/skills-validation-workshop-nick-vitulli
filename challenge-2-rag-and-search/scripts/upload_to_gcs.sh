#!/usr/bin/env bash
# ==============================================================================
# Script to upload Slap-Ball FAQs to Google Cloud Storage (GCS)
# ==============================================================================

set -euo pipefail

# Check if project ID is provided or set
PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null || echo "")}"
if [ -z "$PROJECT_ID" ]; then
    echo "Error: GOOGLE_CLOUD_PROJECT is not set."
    echo "Usage: export GOOGLE_CLOUD_PROJECT=\"your-gcp-project-id\" && ./scripts/upload_to_gcs.sh [bucket-name] [region]"
    exit 1
fi

BUCKET_NAME="${1:-${PROJECT_ID}-slap-ball-rag-bucket}"
REGION="${2:-us-central1}"

echo "=========================================================="
echo " Google Cloud Storage Upload for Slap-Ball RAG Data"
echo " Project: $PROJECT_ID"
echo " Bucket:  gs://${BUCKET_NAME}"
echo " Region:  $REGION"
echo "=========================================================="

# 1. Create the bucket if it does not already exist
if gcloud storage buckets describe "gs://${BUCKET_NAME}" >/dev/null 2>&1; then
    echo "[✓] Bucket gs://${BUCKET_NAME} already exists."
else
    echo "[+] Creating bucket gs://${BUCKET_NAME} in ${REGION}..."
    gcloud storage buckets create "gs://${BUCKET_NAME}" \
        --project="${PROJECT_ID}" \
        --location="${REGION}" \
        --uniform-bucket-level-access
    echo "[✓] Bucket created successfully."
fi

# 2. Upload all data files
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="$(dirname "$SCRIPT_DIR")/data"

echo "[+] Uploading individual FAQ .txt files to gs://${BUCKET_NAME}/faqs/ ..."
gcloud storage cp "${DATA_DIR}/faqs/*.txt" "gs://${BUCKET_NAME}/faqs/"

echo "[+] Uploading all data files from ${DATA_DIR} to gs://${BUCKET_NAME}/slap-ball-data/ ..."
gcloud storage cp "${DATA_DIR}/slap_ball_faqs.jsonl" "gs://${BUCKET_NAME}/slap-ball-data/"
gcloud storage cp "${DATA_DIR}/slap_ball_faqs.md" "gs://${BUCKET_NAME}/slap-ball-data/"
gcloud storage cp "${DATA_DIR}/slap_ball_faqs.json" "gs://${BUCKET_NAME}/slap-ball-data/"

echo "=========================================================="
echo " Upload Complete! Files in GCS:"
gcloud storage ls "gs://${BUCKET_NAME}/faqs/"
gcloud storage ls "gs://${BUCKET_NAME}/slap-ball-data/"
echo "=========================================================="
echo "GCS URIs for Vertex AI Datastore configuration:"
echo " - Individual .txt files:                   gs://${BUCKET_NAME}/faqs/*"
echo " - JSONL (Discovery Engine / Vertex Search): gs://${BUCKET_NAME}/slap-ball-data/slap_ball_faqs.jsonl"
echo " - Markdown (Vertex RAG Engine):            gs://${BUCKET_NAME}/slap-ball-data/slap_ball_faqs.md"
echo "=========================================================="
