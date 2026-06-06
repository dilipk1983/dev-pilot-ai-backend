import os
import logging
from pathlib import Path

import httpx
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings


logger = logging.getLogger(__name__)


class VectorStore:
    def __init__(self, index_path: str, embedding_model: str = "text-embedding-3-small"):
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Add it to backend/.env before syncing cards."
            )

        self.index_path = index_path
        self._http_client = self.__build_http_client()
        self.embeddings = OpenAIEmbeddings(
            model=embedding_model,
            http_client=self._http_client,
        )
        self._store = self.__load_vector_store()

    def __build_http_client(self) -> httpx.Client:
        self.__configure_ssl_env()

        verify_ssl = os.getenv("OPENAI_VERIFY_SSL", "true").lower() not in {
            "0",
            "false",
            "no",
        }
        ca_bundle = os.getenv("OPENAI_CA_BUNDLE", "").strip()

        if ca_bundle and not Path(ca_bundle).exists():
            logger.error("Configured CA bundle file not found", extra={"ca_bundle": ca_bundle})
            raise RuntimeError(
                f"OPENAI_CA_BUNDLE points to a missing file: {ca_bundle}. "
                "Mount the certificate file in the backend container or update OPENAI_CA_BUNDLE."
            )

        verify: bool | str = True
        if not verify_ssl:
            verify = False
        elif ca_bundle:
            verify = ca_bundle

        logger.info(
            "Configured OpenAI HTTP client SSL",
            extra={
                "verify_ssl": verify_ssl,
                "has_ca_bundle": bool(ca_bundle),
                "ca_bundle_exists": bool(ca_bundle and Path(ca_bundle).exists()),
            },
        )

        return httpx.Client(verify=verify, timeout=30.0)

    @staticmethod
    def __configure_ssl_env() -> None:
        ca_bundle = os.getenv("OPENAI_CA_BUNDLE", "").strip()
        if not ca_bundle:
            logger.debug("OPENAI_CA_BUNDLE not set; requests CA env variables not updated")
            return

        os.environ.setdefault("REQUESTS_CA_BUNDLE", ca_bundle)
        os.environ.setdefault("SSL_CERT_FILE", ca_bundle)
        logger.info("Propagated CA bundle to requests SSL env vars", extra={"ca_bundle": ca_bundle})

    def initialize_if_empty(self, documents: list[Document], ids: list[str]) -> bool:
        if self._store is not None:
            return False

        self._store = FAISS.from_documents(documents, self.embeddings, ids=ids)
        self.save()
        return True

    def get_document(self, doc_id: str) -> Document | None:
        if self._store is None:
            return None

        doc = self._store.docstore.search(doc_id)
        if isinstance(doc, Document):
            return doc
        return None

    def delete(self, ids: list[str]) -> None:
        if self._store is None:
            return
        self._store.delete(ids=ids)

    def add_documents(self, documents: list[Document], ids: list[str]) -> None:
        if self._store is None:
            self._store = FAISS.from_documents(documents, self.embeddings, ids=ids)
            return
        self._store.add_documents(documents, ids=ids)

    def save(self) -> None:
        if self._store is not None:
            self._store.save_local(self.index_path)

    def __load_vector_store(self) -> FAISS | None:
        index_file = Path(self.index_path) / "index.faiss"
        pkl_file = Path(self.index_path) / "index.pkl"

        if index_file.exists() and pkl_file.exists():
            logger.info("Loading existing FAISS index", extra={"index_path": self.index_path})
            return FAISS.load_local(
                self.index_path,
                self.embeddings,
                allow_dangerous_deserialization=True,
            )
        logger.info("No existing FAISS index found", extra={"index_path": self.index_path})
        return None
    
    def similarity_search(self, query: str, k: int = 4,):
        if self._store is None:
            logger.warning("Similarity search requested before vector index initialization", extra={"index_path": self.index_path})
            return []
        return self._store.similarity_search(query, k=k)
