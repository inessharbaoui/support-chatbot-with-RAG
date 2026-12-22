"""Called by setup.bat: prepares the chosen language model and says what is missing."""
import shutil, subprocess
from src import config as c, llm

name = c.llm_provider()
print(f"Language model: {llm.describe()}")
if name == "ollama":
    if not shutil.which("ollama"):
        print("\nNO LANGUAGE MODEL YET: Ollama is not installed and no API key was found.")
        print("Easiest fix: put a free key in the .env file (see README), then run run.bat.")
    else:
        subprocess.run(["ollama", "pull", c.OLLAMA_MODEL])
elif not __import__("os").environ.get(c.CLOUD.get(name, ("",))[0]):
    print(f"\nWARNING: no key found for {name}. Open the .env file and paste your key.")
else:
    print("Cloud API key found. Nothing to download.")
