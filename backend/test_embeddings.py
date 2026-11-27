from sentence_transformers import SentenceTransformer


model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

texts = [
    "Customers can return products within 30 days.",
    "Refunds are processed after the returned product is inspected.",
]

embeddings = model.encode(texts)

print("Number of texts:", len(embeddings))
print("Embedding dimension:", embeddings.shape[1])
print("First vector:")
print(embeddings[0])