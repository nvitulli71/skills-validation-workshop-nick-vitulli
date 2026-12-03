# Terraform for Slap-Ball RAG Infrastructure

This Terraform module automates the provisioning of Google Cloud infrastructure for the Slap-Ball RAG Multi-Agent system.

## Resources Provisioned

1. **APIs**:
   - `discoveryengine.googleapis.com` (Vertex AI Search / Agent Builder)
   - `aiplatform.googleapis.com` (Vertex AI)
   - `storage.googleapis.com` (Cloud Storage)
   - `iam.googleapis.com` (IAM)
2. **Cloud Storage (GCS)**:
   - Storage bucket (`<project_id>-slap-ball-rag-bucket`)
   - Automated upload of all 50 FAQ `.txt` files to `gs://<bucket>/faqs/`
   - Automated upload of `slap_ball_faqs.jsonl` and `slap_ball_faqs.md` to `gs://<bucket>/slap-ball-data/`
3. **Vertex AI Search (Discovery Engine)**:
   - Data Store: `slap-ball-faq-store`
   - Search Engine Application: `slap-ball-faq-store-search-app`
4. **Service Account & IAM**:
   - `slap-ball-agent-sa` with `roles/discoveryengine.viewer`, `roles/aiplatform.user`, and `roles/storage.objectViewer`

---

## Quickstart

### 1. Authenticate & Configure Variables

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` and set your `project_id`:
```hcl
project_id = "your-gcp-project-id"
region     = "us-central1"
location   = "global"
```

### 2. Initialize and Apply

```bash
terraform init
terraform plan
terraform apply
```

### 3. Connect to Agent

After `terraform apply` finishes, it will output the exact `.env` configuration:

```bash
terraform output env_file_configuration
```

Copy the values into your project `.env` file at the root of `challenge-2-rag-and-search/.env`.

---

### 4. Data Import (Console or CLI)

Once the data store is provisioned:
1. Go to **Google Cloud Console** $\rightarrow$ **Agent Builder** $\rightarrow$ **Data Stores** $\rightarrow$ `slap-ball-faq-store`.
2. Click **Import Data** $\rightarrow$ **Cloud Storage**.
3. Select `gs://<your-bucket>/faqs/*` (or `gs://<your-bucket>/slap-ball-data/slap_ball_faqs.jsonl`).
4. Click **Import**. Vertex AI Search will index the 50 FAQs.
