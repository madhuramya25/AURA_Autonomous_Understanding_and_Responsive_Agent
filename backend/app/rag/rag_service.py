import os
import sys
from backend.app.config import settings

class RAGService:
    def __init__(self):
        self.enabled = False
        self.client = None
        self.collection = None
        
        # Gracefully handle ChromaDB loading
        try:
            import chromadb
            # Create persistent directory
            os.makedirs(settings.CHROMA_DB_PATH, exist_ok=True)
            self.client = chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)
            self.collection = self.client.get_or_create_collection("pediatric_guidelines")
            self.enabled = True
            print("ChromaDB persistent RAG service initialized successfully.")
        except Exception as e:
            print(f"[RAG] Persistent ChromaDB initialization failed: {str(e)}. Attempting ephemeral client...", file=sys.stderr)
            try:
                import chromadb
                self.client = chromadb.EphemeralClient()
                self.collection = self.client.get_or_create_collection("pediatric_guidelines")
                self.enabled = True
                print("ChromaDB Ephemeral RAG service initialized successfully.")
            except Exception as ex:
                print(f"[RAG WARNING] RAG layer disabled: Both ChromaDB persistent and ephemeral initializations failed. {str(ex)}", file=sys.stderr)
                self.enabled = False

    def ingest_document(self, doc_id: str, text: str, metadata: dict = None):
        """Adds a document chunk and metadata to the vector DB."""
        if not self.enabled or not self.collection:
            print("[RAG] Ingestion skipped: RAG service is disabled.")
            return
        try:
            self.collection.add(
                documents=[text],
                metadatas=[metadata or {}],
                ids=[doc_id]
            )
            print(f"[RAG] Document {doc_id} ingested successfully.")
        except Exception as e:
            print(f"[RAG] Document ingestion error: {str(e)}", file=sys.stderr)

    def query_documents(self, query_text: str, n_results: int = 3) -> list:
        """Retrieves matching document strings using semantic vector search."""
        if not self.enabled or not self.collection:
            return []
        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=n_results
            )
            # Retrieve documents list
            docs = results.get("documents", [[]])[0]
            return docs
        except Exception as e:
            print(f"[RAG] Search query error: {str(e)}", file=sys.stderr)
            return []

# Singleton RAG Service
rag_service = RAGService()
