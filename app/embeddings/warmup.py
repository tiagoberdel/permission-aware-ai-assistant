from app.embeddings.embeddings import get_embeddings


def warmup_embeddings() -> None:
    """Load the embedding model and execute an initial inference."""
    embeddings = get_embeddings()
    embeddings.embed_query("Andino startup warmup")
