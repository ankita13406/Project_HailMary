# Load backend/.env (if present) before anything reads the environment.
# Real environment variables always win over .env values.
from dotenv import load_dotenv

load_dotenv()
