from agent import Agent
from config import MODERATOR_MODEL
import json



class Moderator(Agent):
    def __init__(self):
        super().__init__()


    # Read moderation prompt from file
    
    def moderate_question(self, question) -> dict:
        chat_completion = self.client.chat.completions.create(
            model=MODERATOR_MODEL,
            messages=[
                {"role": "system", "content": Agent.read_prompt_system_file("prompts/prompt_moderator_system.txt")},
                {"role": "user", "content": question},
            ],
            response_format={"type": "json_object", "schema": {"prompt_injection_detected": "boolean"}},
            temperature=0
        )

        content = chat_completion.choices[0].message.content

        moderation_response = json.loads(content) # Déserialisation JSON -> Python dict 

        return moderation_response