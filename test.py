import os
from dotenv import load_dotenv
load_dotenv()

print("Testing imports...")

try:
    from tools import read_data_tool
    print("✅ tools imported")
except Exception as e:
    print(f"❌ tools error: {e}")

try:
    from agents import financial_analyst
    print("✅ agents imported")
except Exception as e:
    print(f"❌ agents error: {e}")

try:
    from task import financial_analysis_task
    print("✅ task imported")
except Exception as e:
    print(f"❌ task error: {e}")

print("\nTesting PDF read...")
try:
    result = read_data_tool("data/TSLA-Q2-2025-Update.pdf")
    print(f"✅ PDF read success - {len(result)} characters")
except Exception as e:
    print(f"❌ PDF read error: {e}")

print("\nTesting crew kickoff...")
try:
    from crewai import Crew, Process
    crew = Crew(
        agents=[financial_analyst],
        tasks=[financial_analysis_task],
        process=Process.sequential,
    )
    result = crew.kickoff({'query': 'What are the key financial highlights?'})
    print(f"✅ Crew success: {str(result)[:200]}")
except Exception as e:
    import traceback
    print(f"❌ Crew error: {e}")
    print(traceback.format_exc())
