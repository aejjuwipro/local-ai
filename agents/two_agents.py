import ollama

MODEL = "qwen3.5:4b"

def run_agent(role_prompt: str, user_input: str, temp: float = 0.3) -> str:
    """Helper function to run a single local agent."""
    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": role_prompt},
            {"role": "user", "content": user_input},
        ],
        options={"temperature": temp}
    )
    return response["message"]["content"]

# --- AGENT 1: The Technical Analyst ---
analyst_prompt = """
You are a precise Technical Analyst. 
Analyze the user's topic and extract 4-5 core facts, pros, and cons. 
Output ONLY a concise, factual bulleted list. Do not write an intro or outro.
"""

# --- AGENT 2: The Content Writer ---
writer_prompt = """
You are an engaging Tech Writer. 
Take the provided bulleted research notes and turn them into a short, 
clear, 2-paragraph summary for a general audience. Maintain all facts accurately.
"""

# --- ORCHESTRATION (Sequential Handoff) ---
if __name__ == "__main__":
    topic = "Running local LLMs vs cloud APIs for small businesses"
    
    print("🤖 Agent 1 (Analyst) is researching...")
    research_notes = run_agent(analyst_prompt, topic, temp=0.1)
    print(f"\n--- Agent 1 Output ---\n{research_notes}\n")
    
    print("✍️ Agent 2 (Writer) is drafting...")
    final_article = run_agent(writer_prompt, f"Research Notes:\n{research_notes}", temp=0.7)
    print(f"\n--- Agent 2 Output ---\n{final_article}")
