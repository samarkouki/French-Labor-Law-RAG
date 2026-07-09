import json

from agent import Agent
from config import LLM_MODEL




class QuestionDecomposer(Agent):
    def __init__(self):
        super().__init__()


    
    def decompose_question(self, question):
        # Read prompt from file
        prompt_context = QuestionDecomposer.read_prompt_system_file("prompts/prompt_question_decomposition.txt")
        
        # Call the LLM to decompose the question
        chat_completion = self.client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": prompt_context},
                {"role": "user", "content": question},
            ],
            temperature=0,
        )
        
        content = chat_completion.choices[0].message.content

        decomposed_question = json.loads(content)  # Convert JSON string to Python dict
        
        return decomposed_question