from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
MODEL = "gemini-3.5-flash-lite"
TEMPERATURE=0
