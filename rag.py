import json

from agent import Agent
from config import LLM_MODEL



class Rag(Agent):
    def __init__(self):
        super().__init__()
        

    
    def compose_prompt_with_chunks(self, chunks: list) -> str:
        # complète prompt système avec les chunks récupérés depuis la base

        prompt_context = Rag.read_prompt_system_file("prompts/prompt_rag_system.txt")
        prompt_context_composed = prompt_context.replace("{{chunks}}", "\n".join(chunks))
        
        return prompt_context_composed
    

    # Appel LLM RAG
    def get_response_from_llm_rag(self, list_chunks, user_prompt):
        chat_completion = self.client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": self.compose_prompt_with_chunks(list_chunks)},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0,
        )
        return chat_completion.choices[0].message.content        
    

    
