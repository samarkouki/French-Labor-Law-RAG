from groq import Groq
from config import GROQ_API_KEY


class Agent:
    def __init__(self):
        self.client = Groq(API_KEY = GROQ_API_KEY)

    @staticmethod
    def read_prompt_system_file(file_path):
        with open(file_path, 'r') as file:
            return file.read()