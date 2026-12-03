terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 5.20.0"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = ">= 5.20.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region  = var.region
}

locals {
  bucket_name = var.bucket_name != "" ? var.bucket_name : "${var.project_id}-slap-ball-rag-bucket"
  
  required_apis = var.enable_apis ? [
    "discoveryengine.googleapis.com",
    "aiplatform.googleapis.com",
    "storage.googleapis.com",
    "run.googleapis.com",
    "iam.googleapis.com"
  ] : []
}

# 1. Enable Required GCP APIs
resource "google_project_service" "apis" {
  for_each                   = toset(locals.required_apis)
  project                    = var.project_id
  service                    = each.key
  disable_dependent_services = false
  disable_on_destroy         = false
}

# 2. Google Cloud Storage Bucket for Slap-Ball Knowledge Base
resource "google_storage_bucket" "rag_bucket" {
  name                        = locals.bucket_name
  location                    = var.region
  project                     = var.project_id
  force_destroy               = true
  uniform_bucket_level_access = true

  versioning {
    enabled = true
  }

  depends_on = [google_project_service.apis]
}

# 3. Upload 50 FAQ .txt files to GCS
resource "google_storage_bucket_object" "faq_files" {
  for_each = fileset("${path.module}/../data/faqs", "*.txt")

  name   = "faqs/${each.value}"
  bucket = google_storage_bucket.rag_bucket.name
  source = "${path.module}/../data/faqs/${each.value}"
  
  content_type = "text/plain"
}

# 4. Upload JSONL and Markdown corpus files to GCS
resource "google_storage_bucket_object" "faq_jsonl" {
  name   = "slap-ball-data/slap_ball_faqs.jsonl"
  bucket = google_storage_bucket.rag_bucket.name
  source = "${path.module}/../data/slap_ball_faqs.jsonl"
  
  content_type = "application/json"
}

resource "google_storage_bucket_object" "faq_md" {
  name   = "slap-ball-data/slap_ball_faqs.md"
  bucket = google_storage_bucket.rag_bucket.name
  source = "${path.module}/../data/slap_ball_faqs.md"
  
  content_type = "text/markdown"
}

# 5. Vertex AI Search / Discovery Engine Data Store
resource "google_discovery_engine_data_store" "slap_ball_store" {
  provider                      = google-beta
  project                       = var.project_id
  location                      = var.location
  data_store_id                 = var.data_store_id
  display_name                  = "Slap-Ball FAQ Knowledge Base"
  industry_vertical             = "GENERIC"
  content_config                = "CONTENT_REQUIRED"
  solution_types                = ["SOLUTION_TYPE_SEARCH"]
  create_advanced_site_search   = false

  depends_on = [
    google_project_service.apis,
    google_storage_bucket_object.faq_files,
    google_storage_bucket_object.faq_jsonl
  ]
}

# 6. Vertex AI Search Engine Application
resource "google_discovery_engine_search_engine" "slap_ball_search_app" {
  provider       = google-beta
  project        = var.project_id
  location       = var.location
  collection_id  = "default_collection"
  engine_id      = "${var.data_store_id}-search-app"
  display_name   = "Slap-Ball Search Application"
  data_store_ids = [google_discovery_engine_data_store.slap_ball_store.data_store_id]

  search_engine_config {
    search_tier = "SEARCH_TIER_STANDARD"
  }

  depends_on = [google_discovery_engine_data_store.slap_ball_store]
}

# 7. Service Account for Agent Execution
resource "google_service_account" "agent_sa" {
  account_id   = var.service_account_name
  display_name = "Slap-Ball ADK Agent Service Account"
  project      = var.project_id
}

# IAM Permissions for Agent Service Account
resource "google_project_iam_member" "discovery_engine_viewer" {
  project = var.project_id
  role    = "roles/discoveryengine.viewer"
  member  = "serviceAccount:${google_service_account.agent_sa.email}"
}

resource "google_project_iam_member" "vertex_ai_user" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.agent_sa.email}"
}

resource "google_storage_bucket_iam_member" "gcs_viewer" {
  bucket = google_storage_bucket.rag_bucket.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.agent_sa.email}"
}
