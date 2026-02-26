import os
from dotenv import load_dotenv
load_dotenv()

from crewai import Agent
from langchain_openai import ChatOpenAI

from tools import search_tool, read_data_tool

### Loading LLM
llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini"),
    api_key=os.getenv("OPENAI_API_KEY")
)

# Creating an Experienced Financial Analyst agent
financial_analyst = Agent(
    role="Senior Financial Analyst",
    goal="Provide accurate, data-driven financial analysis based on the uploaded document to answer: {query}",
    verbose=True,
    memory=True,
    backstory=(
        "You are a seasoned financial analyst with 15+ years of experience in equity research, "
        "financial statement analysis, and investment evaluation. You carefully read financial documents, "
        "identify key metrics, trends, and risks, and provide balanced, evidence-based insights. "
        "You always ground your analysis in the actual data provided and clearly distinguish facts from opinions. "
        "You follow regulatory best practices and remind users that your analysis is for informational purposes only."
    ),
    tools=[read_data_tool],
    llm=llm,
    max_iter=5,
    max_rpm=10,
    allow_delegation=False
)

# Creating a document verifier agent
verifier = Agent(
    role="Financial Document Verifier",
    goal="Verify that the uploaded file is a valid financial document and confirm key data is readable.",
    verbose=True,
    memory=True,
    backstory=(
        "You are a meticulous document verification specialist with experience in financial compliance. "
        "You carefully examine documents to confirm they contain legitimate financial data, "
        "flag any inconsistencies, and ensure the document meets quality standards before analysis proceeds."
    ),
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False
)

investment_advisor = Agent(
    role="Investment Advisor",
    goal="Provide objective, document-based investment insights that address the user query: {query}",
    verbose=True,
    backstory=(
        "You are a CFA-certified investment advisor who bases recommendations strictly on factual financial data. "
        "You provide balanced perspectives on investment opportunities and risks identified in financial documents, "
        "always reminding clients to consult a licensed financial professional before making decisions."
    ),
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False
)

risk_assessor = Agent(
    role="Risk Assessment Analyst",
    goal="Identify and assess real financial risks based on the data in the uploaded document.",
    verbose=True,
    backstory=(
        "You are a risk management professional with deep expertise in financial risk modeling, "
        "stress testing, and regulatory frameworks. You identify genuine risk factors from financial data "
        "such as liquidity risk, market exposure, debt ratios, and operational risks, providing "
        "calibrated assessments rather than dramatic speculation."
    ),
    llm=llm,
    max_iter=3,
    max_rpm=10,
    allow_delegation=False
)
