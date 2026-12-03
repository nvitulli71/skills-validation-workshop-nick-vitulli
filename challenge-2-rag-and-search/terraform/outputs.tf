output "project_id" {
  description = "Google Cloud Project ID."
  value       = var.project_id
}

output "gcs_bucket_name" {
  description = "Name of the GCS Bucket storing Slap-Ball FAQ files."
  value       = google_storage_bucket.rag_bucket.name
}

output "gcs_faqs_uri" {
  description = "GCS URI prefix for individual FAQ text files."
  value       = "gs://${google_storage_bucket.rag_bucket.name}/faqs/*"
}

output "gcs_jsonl_uri" {
  description = "GCS URI for the structured JSONL FAQ dataset."
  value       = "gs://${google_storage_bucket.rag_bucket.name}/slap-ball-data/slap_ball_faqs.jsonl"
}

output "data_store_id" {
  description = "Data Store ID for Vertex AI Search."
  value       = google_discovery_engine_data_store.slap_ball_store.data_store_id
}

output "data_store_resource_name" {
  description = "Full resource name of the Vertex AI Search Data Store."
  value       = "projects/${var.project_id}/locations/${var.location}/collections/default_collection/dataStores/${google_discovery_engine_data_store.slap_ball_store.data_store_id}"
}

output "search_engine_id" {
  description = "Search Engine App ID."
  value       = google_discovery_engine_search_engine.slap_ball_search_app.engine_id
}

output "service_account_email" {
  description = "Email of the provisioned agent Service Account."
  value       = google_service_account.agent_sa.email
}

output "env_file_configuration" {
  description = "Recommended environment variables to put in your .env file."
  value       = <<-EOT
    GOOGLE_GENAI_USE_VERTEXAI=True
    GOOGLE_CLOUD_PROJECT=${var.project_id}
    GOOGLE_CLOUD_LOCATION=${var.location}
    DATASTORE_ID=projects/${var.project_id}/locations/${var.location}/collections/default_collection/dataStores/${google_discovery_engine_data_store.slap_ball_store.data_store_id}
  EOT
}
