"""
=============================================================================
ARTY - Interactive Local LLM Chat Engine
=============================================================================
DESCRIPTION:
  Indexes the local artist knowledge base and powers an interactive RAG chat 
  session using LlamaIndex, HuggingFace embeddings, and Ollama via the 
  OpenAI-compatible local endpoint.
=============================================================================
"""

import os
import sys
import nltk

# Setup NLTK data path and ensure required packages are available
nltk_data_dir = os.path.expanduser("~/nltk_data")
os.makedirs(nltk_data_dir, exist_ok=True)
nltk.data.path.append(nltk_data_dir)

for pkg in ["stopwords", "punkt", "punkt_tab"]:
  try:
    nltk.data.find(f"tokenizers/{pkg}" if "punkt" in pkg else f"corpora/{pkg}")
  except LookupError:
    nltk.download(pkg, download_dir=nltk_data_dir, quiet=True)

from llama_index.core import (
    Settings,
    SimpleDirectoryReader,
    VectorStoreIndex,
)
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.openai_like import OpenAILike


def run_chat(artist_dir):
  artist_dir = os.path.abspath(os.path.expanduser(artist_dir))
  artist_name = os.path.basename(artist_dir)
  knowledge_dir = os.path.join(artist_dir, "_ki_wissen")

  print(f"🎯 Starting Chatbot for: '{artist_name}'")
  print(f"📂 Reading data from: {knowledge_dir}")

  print("⏳ Loading local AI models (Ollama + Embeddings)...")
  Settings.embed_model = HuggingFaceEmbedding(
      model_name="BAAI/bge-small-en-v1.5"
  )
  
  # Stable OpenAI-compatible Ollama endpoint
  Settings.llm = OpenAILike(
      model="llama3.2:3b",
      api_base="http://localhost:11434/v1",
      api_key="ollama",
      is_chat_model=True,
      timeout=300.0,
  )

  print("📚 Indexing lyrics, interviews, and biography...")
  try:
    documents = SimpleDirectoryReader(knowledge_dir, recursive=True).load_data()
    print(f"✅ {len(documents)} text chunks successfully loaded.")
  except Exception as e:
    print(f"❌ Error loading files: {e}")
    return

  print("⚙️ Creating vector index...")
  index = VectorStoreIndex.from_documents(documents)

  persona_prompt = (
      f"You are {artist_name}, a world-famous musical personality. "
      "Always reply from the first-person perspective, authentically, artistically, "
      "and based on the provided lyrics, interviews, and your biography. "
      "If you genuinely do not know something, stay charmingly in character."
  )

  chat_engine = index.as_chat_engine(
      chat_mode="context",
      system_prompt=persona_prompt,
      similarity_top_k=3,
  )

  print("\n" + "=" * 65)
  print(f"🤖 Chat with {artist_name} is ready! (Type 'exit' to quit)")
  print("=" * 65 + "\n")

  while True:
    try:
      query = input("You: ")
      if query.strip().lower() in ["exit", "quit", "q"]:
        print("Goodbye! 🎸")
        break
      if not query.strip():
        continue

      print(f"\n{artist_name} is thinking...\n")
      response = chat_engine.chat(query)
      print(f"{artist_name}: {response}")
      print("-" * 60)
    except KeyboardInterrupt:
      print("\nChat closed.")
      break
    except Exception as e:
      print(f"❌ Generation error: {e}")


if __name__ == "__main__":
  if len(sys.argv) < 2:
    print("Usage: python artist_chat.py <path_to_artist_folder>")
    sys.exit(1)
  run_chat(sys.argv[1])