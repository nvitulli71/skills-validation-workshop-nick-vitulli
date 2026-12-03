"""
Google Cloud RAG Datastore Setup Script for Slap-Ball Knowledge Base

This script demonstrates creating and populating a RAG Datastore on Google Cloud
using two leading options:
1. Vertex AI Search / Discovery Engine (Agent Platform Search)
2. Vertex AI RAG Engine (RagCorpus with embedding index)
"""

import os
import sys
import json
from pathlib import Path

def setup_vertex_ai_search(project_id: str, location: str = "global", datastore_id: str = "slap-ball-faq-store"):
    """
    Creates a Discovery Engine / Vertex AI Search Datastore and imports the Slap-Ball JSONL dataset.
    """
    try:
        from google.cloud import discoveryengine_v1 as discoveryengine
        print(f"[Vertex AI Search] Initializing Client for project: {project_id}...")

        client = discoveryengine.DataStoreServiceClient()
        parent = f"projects/{project_id}/locations/{location}/collections/default_collection"

        # Check or Create Datastore
        data_store = discoveryengine.DataStore(
            display_name="Slap-Ball Knowledge Store",
            industry_vertical=discoveryengine.DataStore.IndustryVertical.GENERIC,
            solution_types=[discoveryengine.SolutionType.SOLUTION_TYPE_SEARCH],
            content_config=discoveryengine.DataStore.ContentConfig.CONTENT_REQUIRED,
        )

        request = discoveryengine.CreateDataStoreRequest(
            parent=parent,
            data_store=data_store,
            data_store_id=datastore_id,
        )

        print(f"[Vertex AI Search] Creating DataStore '{datastore_id}' in {parent}...")
        operation = client.create_data_store(request=request)
        response = operation.result()
        print(f"[Vertex AI Search] DataStore created successfully: {response.name}")

        # Document Ingestion
        doc_client = discoveryengine.DocumentServiceClient()
        doc_parent = f"{parent}/dataStores/{datastore_id}/branches/default_branch"
        
        data_path = Path(__file__).parent.parent / "data" / "slap_ball_faqs.jsonl"
        print(f"[Vertex AI Search] Ingesting documents from {data_path} into {doc_parent}...")
        
        # Ingesting documents
        with open(data_path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                item = json.loads(line)
                doc = discoveryengine.Document(
                    id=item["id"],
                    struct_data=item,
                    content=discoveryengine.Document.Content(
                        raw_bytes=f"Category: {item['category']}\nQuestion: {item['question']}\nAnswer: {item['answer']}".encode("utf-8"),
                        mime_type="text/plain",
                    )
                )
                doc_client.create_document(parent=doc_parent, document=doc, document_id=item["id"])
        
        print(f"[Vertex AI Search] Successfully ingested 50 FAQ documents into {datastore_id}.")
        return response.name

    except ImportError:
        print("[!] google-cloud-discoveryengine is not installed. Install via: pip install google-cloud-discoveryengine")
    except Exception as e:
        print(f"[!] Error setting up Vertex AI Search: {e}")

def setup_vertex_rag_engine(project_id: str, location: str = "us-central1", corpus_name: str = "slap_ball_corpus"):
    """
    Creates a Vertex AI RAG Engine Corpus and imports the Slap-Ball FAQ dataset.
    """
    try:
        import vertexai
        from vertexai.preview import rag

        print(f"[Vertex RAG Engine] Initializing Vertex AI in {location}...")
        vertexai.init(project=project_id, location=location)

        # 1. Create RAG Corpus with standard Gecko / text-embedding-004
        embedding_model_config = rag.EmbeddingModelConfig(
            publisher_model="publishers/google/models/text-embedding-004"
        )
        
        print(f"[Vertex RAG Engine] Creating RagCorpus: '{corpus_name}'...")
        corpus = rag.create_corpus(
            display_name=corpus_name,
            embedding_model_config=embedding_model_config,
        )
        print(f"[Vertex RAG Engine] RagCorpus created: {corpus.name}")

        # 2. Upload file
        data_path = str(Path(__file__).parent.parent / "data" / "slap_ball_faqs.md")
        print(f"[Vertex RAG Engine] Uploading {data_path} to corpus...")
        rag_file = rag.upload_file(
            corpus_name=corpus.name,
            path=data_path,
            display_name="slap_ball_faqs.md",
            description="50 Official FAQs for Slap-Ball rules, history, and leagues."
        )
        print(f"[Vertex RAG Engine] File uploaded successfully: {rag_file.name}")
        return corpus.name

    except ImportError:
        print("[!] google-cloud-aiplatform is not installed. Install via: pip install google-cloud-aiplatform")
    except Exception as e:
        print(f"[!] Error setting up Vertex RAG Engine: {e}")

if __name__ == "__main__":
    project = os.getenv("GOOGLE_CLOUD_PROJECT", "your-gcp-project-id")
    print(f"=== Slap-Ball RAG Datastore Setup Utility (Target Project: {project}) ===")
    print("1. Set up Vertex AI Search / Discovery Engine Datastore")
    print("2. Set up Vertex AI RAG Engine Corpus")
    print("Run with: python scripts/setup_gcp_rag_datastore.py")
