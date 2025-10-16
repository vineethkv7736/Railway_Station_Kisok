import os
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class SimpleRAG:
    def __init__(self, kb_path="data/knowledge.json"):
        if os.path.exists(kb_path):
            with open(kb_path, "r") as f:
                self.docs = json.load(f)
        else:
            self.docs = [{"question": "history", "answer": "Indian Railways started in 1853..."}]

        self.vectorizer = TfidfVectorizer()
        self.doc_texts = [d["question"] for d in self.docs]
        self.doc_matrix = self.vectorizer.fit_transform(self.doc_texts)

    def query(self, q):
        q_vec = self.vectorizer.transform([q])
        scores = cosine_similarity(q_vec, self.doc_matrix).flatten()
        idx = scores.argmax()
        return self.docs[idx]["answer"]

rag = SimpleRAG()