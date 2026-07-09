import chromadb
import os
os.environ["HF_HUB_DISABLE_XET"] = "1"
from sentence_transformers import SentenceTransformer
from config import EMBEDDING_MODEL
import pandas


class VectorDB:
	def __init__(self, vector_db_path="", corpus_df=None):
		if os.path.exists(vector_db_path):
			self.load_vector_db(vector_db_path)
		elif corpus_df is not None and not corpus_df.empty:
			self.create_vector_db(vector_db_path, corpus_df)

	def load_vector_db(self, vector_db_path):
		print("Loading Vector DB")
		self.chroma_vector_db = chromadb.PersistentClient(path=vector_db_path)
		collection = self.chroma_vector_db.get_collection(name="rag_knowledge")
		if "embedding_model" in collection.metadata.keys():
			self.sentence_transformers_object = SentenceTransformer(collection.metadata["embedding_model"])
		else:
			raise(Exception("Error : we miss the embeddings model's name information"))

	def create_vector_db(self, vector_db_path, corpus_df):
		print("Creating Vector DB")
		self.sentence_transformers_object = SentenceTransformer(EMBEDDING_MODEL)
		self.sentence_transformers_object.max_seq_length = 1024
		self.chroma_vector_db = chromadb.PersistentClient(path=vector_db_path)
		collection = self.chroma_vector_db.get_or_create_collection(
			name="rag_knowledge",
			metadata={
				"embedding_model": EMBEDDING_MODEL
			}
		)
		chuncks = list(corpus_df["text"].values)
		embeddings = self.get_embeddings(chuncks)
		collection.add(
			ids=list(corpus_df["id"].values),
			documents=chuncks,
			embeddings=embeddings,
			metadatas=[
				{
					"source": row["source"],           # numéro d'article, ex: "L1111-1"
					"categorie": row["categorie"],
					"etat": row.get("etat", ""),
					"date_debut": row.get("date_debut", "") or "",
					"date_fin": row.get("date_fin", "") or "",
					"section_path": row.get("section_path", "") or "",
				}
				for _, row in corpus_df.iterrows()
			]
		)

	def get_embeddings(self, chuncks):
		embeddings = self.sentence_transformers_object.encode(
			chuncks,
			batch_size=8,
			normalize_embeddings=True,
			show_progress_bar=True
		).tolist()
		return embeddings

	def retrieve(self, question, n=3):
		embedded_question = self.get_embeddings([question])
		collection = self.chroma_vector_db.get_collection("rag_knowledge")
		results = collection.query(query_embeddings=embedded_question, n_results=n)
		return results["documents"][0], results["metadatas"][0]


if __name__ == "__main__":
	vector_db_path = "my_vector_db_test"

	corpus_df = pandas.read_csv("corpus_rag.csv").head(50)
	vector_db_object = VectorDB(vector_db_path, corpus_df)
	documents, metadatas = vector_db_object.retrieve(question="Quelle est la durée de la période d'essai ?")
	for doc, meta in zip(documents, metadatas):
		print(f"[Article {meta['source']}] {doc[:200]}...")