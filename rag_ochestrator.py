import argparse

from rag import Rag
from moderator import Moderator
# from hybrid_base import HybridBase # type: ignore (non encore implémenté) (Partie Samar K.)
from question_decomposer import QuestionDecomposer 




class RagOrchestrator:


    def __init__(self):
        # self.hybrid_base = HybridBase()
        self.rag = Rag()
        self.moderator = Moderator()
        self.question_decomposer = QuestionDecomposer()


    def detect_injection(self, question) -> bool:
        moderation_result = self.moderator.moderate_question(question)
        return moderation_result.get("prompt_injection_detected", False) 



    # Liste des requêtes à partir de la décomposition de la question
    def buil_query_list(self, cleaned_question, atomic_questions):
        query_list = []
        
        if len(atomic_questions) > 1:
            query_list.extend(atomic_questions)
        else:
            query_list.append(cleaned_question)

        
        return query_list
    

    # Deduplication des chunks
    def deduplicate_chunks(self, chunks):
        unique_chunks = {}        
        for result in chunks:
            article_num = result.get("metadata", {}).get("article_num")
            if article_num not in unique_chunks:
                unique_chunks[article_num] = result
            else:
                if result["score"] > unique_chunks[article_num]["score"]:
                    unique_chunks.update({article_num: result})
        
        return unique_chunks


    def retrieve_documents(self, queries, top_k=10):
            
        # Retrieve documents 
        results_retrieved = []
        for query in queries:
            # Récupération des documents via la base hybride
            retrieved = self.hybrid_base.retrieve(query, top_k)
            results_retrieved.append(list(retrieved['documents'][0]))

        # Déduplication des chunks
        list_chunks = self.deduplicate_chunks(
            [chunk for sublist in results_retrieved for chunk in sublist]).values()
        
    
        return list_chunks
    

    def ask_rag_pipeline(self, question, top_k=10, active_moderation=True):
        # Vérification question => modération
        if active_moderation:
            if self.detect_injection(question):
                return {"error": "Tentative de prompt injection détectée."}
            
            # Si pas d'injection => décomposition question
            decomposed_question = self.question_decomposer.decompose_question(question)

            cleaned_question = decomposed_question.get("cleaned_question", question)
            atomic_questions = decomposed_question.get("atomic_questions", [])
            keywords = decomposed_question.get("keywords", [])
            article_refs = decomposed_question.get("article_refs", [])

            queries = self.buil_query_list(cleaned_question, atomic_questions)
            
            # Récupération des documents via la base hybride
            list_chunks = self.retrieve_documents(queries, top_k)
           
            # Récupération de la réponse du LLM via le pipeline RAG
            results_llm_rag = self.rag.get_response_from_llm_rag(list_chunks=list_chunks, user_prompt=question)
        
        else:
            raise ValueError("Impératif : La modération doit être activée pour utiliser le pipeline RAG.")
        
        return results_llm_rag
    



    def run_pipeline(self, question, top_k=10, active_moderation=True):
        response = self.ask_rag_pipeline(question, top_k, active_moderation)
        
        # Print styled response
        print("\n=== RAG Pipeline Response ===")
        print(f"Question: {question}")
        print(f"Response: {response}")


    def parse_rag_user_args(self):
        """
        Récupère les arguments passés depuis le terminal
        pour lancer une question vers le RAG.
        """

        parser = argparse.ArgumentParser(
            description="Assistant RAG Code du travail"
        )

        parser.add_argument(
            "-q",
            "--question",
            type=str,
            required=True,
            help="Question posée par l'utilisateur au RAG"
        )

        parser.add_argument(
            "--top-k",
            type=int,
            default=5,
            help="Nombre de documents/articles à récupérer"
        )

        return parser.parse_args()





if __name__ == "__main__":
    orchestrator = RagOrchestrator()
    args = orchestrator.parse_rag_user_args()
    question = args.question
    orchestrator.run_pipeline(question, top_k=args.top_k, active_moderation=True)



