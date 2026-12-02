
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"


def main():
    model = SentenceTransformer(MODEL_NAME)

    question = "What caused a connection timeout?"

    embedding = model.encode(
        question,
        normalize_embeddings=True
    )

    print("Question:", question)
    print("Model:", MODEL_NAME)
    print("Embedding dimensions:", len(embedding))
    print("First 5 values:", embedding[:5])


if __name__ == "__main__":
    main()

