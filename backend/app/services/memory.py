from chromadb import PersistentClient


def get_memory_client(path: str = "./data/chroma") -> PersistentClient:
    return PersistentClient(path=path)
