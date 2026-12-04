#!/usr/bin/env bash
# ==============================================================================
# Script to upload Alaska Department of Snow (ADS) SOPs to Google Cloud Storage
# ==============================================================================

set -euo pipefail

# Determine GCP Project ID
PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null || echo "")}"
if [ -z "$PROJECT_ID" ]; then
    echo "Error: GOOGLE_CLOUD_PROJECT is not set and no active gcloud project found."
    echo "Usage: export GOOGLE_CLOUD_PROJECT=\"your-gcp-project-id\" && ./scripts/upload_procedures_to_gcs.sh [bucket-name] [region]"
    exit 1
fi

BUCKET_NAME="${1:-${PROJECT_ID}-ads-procedures}"
REGION="${2:-us-central1}"

echo "=========================================================="
echo " Google Cloud Storage Upload for ADS Procedures"
echo " Project: $PROJECT_ID"
echo " Bucket:  gs://${BUCKET_NAME}"
echo " Region:  $REGION"
echo "=========================================================="

# 1. Create GCS bucket if it does not already exist
if gcloud storage buckets describe "gs://${BUCKET_NAME}" >/dev/null 2>&1; then
    echo "[✓] Bucket gs://${BUCKET_NAME} already exists."
else
    echo "[+] Creating bucket gs://${BUCKET_NAME} in region ${REGION}..."
    gcloud storage buckets create "gs://${BUCKET_NAME}" \
        --project="${PROJECT_ID}" \
        --location="${REGION}" \
        --uniform-bucket-level-access
    echo "[✓] Bucket created successfully."
fi

# 2. Upload procedure markdown files and index files
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="$(dirname "$SCRIPT_DIR")/data"

echo "[+] Uploading SOP Markdown files to gs://${BUCKET_NAME}/procedures/ ..."
gcloud storage cp "${DATA_DIR}/procedures/"*.md "gs://${BUCKET_NAME}/procedures/"

echo "[+] Uploading structured index files (JSON / JSONL) to gs://${BUCKET_NAME}/index/ ..."
if [ -f "${DATA_DIR}/ads_procedures.json" ]; then
    gcloud storage cp "${DATA_DIR}/ads_procedures.json" "gs://${BUCKET_NAME}/index/"
fi
if [ -f "${DATA_DIR}/ads_procedures.jsonl" ]; then
    gcloud storage cp "${DATA_DIR}/ads_procedures.jsonl" "gs://${BUCKET_NAME}/index/"
fi

echo "=========================================================="
echo " Upload Complete! Bucket Contents:"
gcloud storage ls --recursive "gs://${BUCKET_NAME}/"
echo "=========================================================="
echo "GCS URIs for Vertex AI Datastore / Agent grounding:"
echo " - SOP Markdown documents: gs://${BUCKET_NAME}/procedures/*.md"
echo " - Structured JSON index:  gs://${BUCKET_NAME}/index/ads_procedures.json"
echo " - JSONL datastore export: gs://${BUCKET_NAME}/index/ads_procedures.jsonl"
echo "=========================================================="
