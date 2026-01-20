"""Google Gemini embeddings client wrapper.

Provides text embedding generation using Google's Generative AI API
with batch processing and rate limiting.

Port of: src/lib/embeddings.ts
"""

import asyncio
import time
from typing import List, Optional

import google.generativeai as genai

from ..config.settings import get_settings


# Global state
_genai_client = None
_model_name: str = "text-embedding-004"


def init_embeddings(api_key: str, embedding_model: Optional[str] = None) -> None:
    """Initialize Google Gemini client for embeddings.

    Args:
        api_key: Google Gemini API key
        embedding_model: Optional model name (default: text-embedding-004)
    """
    global _genai_client, _model_name

    if _genai_client is not None:
        print("Embeddings already initialized")
        return

    genai.configure(api_key=api_key)
    _genai_client = genai

    if embedding_model:
        _model_name = embedding_model

    print(f"Gemini embeddings initialized with model: {_model_name}")


def get_client():
    """Get Gemini client instance.

    Returns:
        Gemini client

    Raises:
        RuntimeError: If embeddings not initialized
    """
    if _genai_client is None:
        raise RuntimeError("Embeddings not initialized. Call init_embeddings first.")
    return _genai_client


async def embed_text(text: str) -> List[float]:
    """Generate embedding for a single text.

    Args:
        text: Text to embed

    Returns:
        Embedding vector as list of floats

    Raises:
        RuntimeError: If embedding generation fails
    """
    try:
        client = get_client()

        # Use the embedding model
        result = client.embed_content(
            model=f"models/{_model_name}",
            content=text,
            task_type="retrieval_document"
        )

        # Extract embedding values
        if hasattr(result, 'embedding') and result.embedding:
            return result.embedding
        else:
            raise RuntimeError("No embedding returned from Gemini API")

    except Exception as e:
        print(f"Error generating embedding: {e}")
        raise


async def embed_texts(
    texts: List[str],
    batch_size: int = 20,
    max_retries: int = 3
) -> List[List[float]]:
    """Generate embeddings for multiple texts with rate limiting.

    Args:
        texts: List of texts to embed
        batch_size: Number of texts to process in each batch
        max_retries: Maximum number of retries on failure

    Returns:
        List of embedding vectors

    Raises:
        RuntimeError: If embedding generation fails after retries
    """
    embeddings: List[List[float]] = []

    # Process in batches
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]

        # Process each text in the batch sequentially
        for text in batch:
            retries = 0
            success = False

            while retries < max_retries and not success:
                try:
                    embedding = await embed_text(text)
                    embeddings.append(embedding)
                    success = True

                    # Small delay between requests
                    await asyncio.sleep(0.05)

                except Exception as e:
                    retries += 1
                    if retries >= max_retries:
                        print(f"Failed to embed text after {max_retries} retries: {e}")
                        raise

                    # Exponential backoff
                    wait_time = (2 ** retries)
                    print(f"Rate limit hit, retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)

        # Rate limiting between batches
        if i + batch_size < len(texts):
            await asyncio.sleep(0.2)

    return embeddings


def is_initialized() -> bool:
    """Check if embeddings are initialized.

    Returns:
        True if initialized, False otherwise
    """
    return _genai_client is not None
