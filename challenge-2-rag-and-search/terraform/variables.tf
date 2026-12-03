variable "project_id" {
  description = "The Google Cloud Project ID where resources will be provisioned."
  type        = string
}

variable "region" {
  description = "The Google Cloud region for storage and compute resources."
  type        = string
  default     = "us-central1"
}

variable "location" {
  description = "The location for Vertex AI Search / Discovery Engine (global or specific multi-region)."
  type        = string
  default     = "global"
}

variable "bucket_name" {
  description = "Name of the Google Cloud Storage bucket for Slap-Ball FAQ data. Defaults to <project_id>-slap-ball-rag-bucket."
  type        = string
  default     = ""
}

variable "data_store_id" {
  description = "Unique ID for the Vertex AI Search / Discovery Engine Data Store."
  type        = string
  default     = "slap-ball-faq-store"
}

variable "enable_apis" {
  description = "Whether to automatically enable required Google Cloud APIs."
  type        = bool
  default     = true
}

variable "service_account_name" {
  description = "Name of the service account used by the ADK agent."
  type        = string
  default     = "slap-ball-agent-sa"
}
