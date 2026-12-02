
from sentence_transformers import SentenceTransformer


def main():
    model = SentenceTransformer("BAAI/bge-small-en-v1.5")

    message = "Database connection failed due to timeout"

    embedding = model.encode(message)

    print("Message:", message)
    print("Embedding dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])


if __name__ == "__main__":
    main()
