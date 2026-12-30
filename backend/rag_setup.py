import os                                                       # Helps work with file paths and folders
from langchain_community.document_loaders import TextLoader     # Reads plain text (.txt) files
from langchain_text_splitters import RecursiveCharacterTextSplitter  # Splits long text into small chunks
from langchain_huggingface import HuggingFaceEmbeddings         # Converts text into numbers (vectors)
from langchain_chroma import Chroma                             # Local vector database to store/search chunks

# File locations
POLICY_FILE = os.path.join("data", "banking_policies.txt")      # Our Horizon Bank rulebook
CHROMA_DIR = "chroma_db"                                        # Folder where ChromaDB saves its data


def get_embeddings():
    """Loads the embedding model that turns sentences into numbers."""
    # all-MiniLM-L6-v2 is small, fast, and free (downloads once on first run)
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")


def build_or_load_vectorstore() -> Chroma:
    """Loads ChromaDB if it already exists, otherwise builds it from banking_policies.txt."""
    embeddings = get_embeddings()

    # Step 1: If chroma_db folder already exists and is not empty, load it directly (saves time)
    if os.path.exists(CHROMA_DIR) and os.listdir(CHROMA_DIR):
        return Chroma(
            persist_directory=CHROMA_DIR,
            embedding_function=embeddings,
        )

    # Step 2: Check that our policy file exists
    if not os.path.exists(POLICY_FILE):
        raise FileNotFoundError(f"Policy file not found at {POLICY_FILE}")

    # Step 3: Load the text from data/banking_policies.txt
    loader = TextLoader(POLICY_FILE, encoding="utf-8")
    documents = loader.load()

    # Step 4: Split the text into small chunks (~400 chars each with 50-char overlap)
    # Overlap keeps sentences and meaning from getting cut off between chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=50,
    )
    chunks = splitter.split_documents(documents)

    # Step 5: Convert chunks into embeddings and save them into ChromaDB
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=CHROMA_DIR,
    )
    return vectorstore


def search_policies(query: str, k: int = 3) -> str:
    """Searches ChromaDB for the 'k' most relevant policy chunks for a customer question."""
    vectorstore = build_or_load_vectorstore()
    results = vectorstore.similarity_search(query, k=k)         # Fetch top 3 matching policy chunks

    if not results:
        return "No matching banking policy found."

    # Join the matching chunks cleanly with a divider
    return "\n\n---\n\n".join([doc.page_content for doc in results])
