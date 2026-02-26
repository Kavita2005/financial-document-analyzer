from crewai import Task

from agents import financial_analyst, verifier
from tools import search_tool, read_data_tool

## Main financial analysis task
financial_analysis_task = Task(
    description=(
        "Analyze the uploaded financial document to answer the user's query: {query}\n"
        "Steps to follow:\n"
        "1. Read the financial document carefully using the provided tool.\n"
        "2. Identify key financial metrics, trends, revenue figures, profitability, and any notable highlights.\n"
        "3. Provide a structured, evidence-based analysis that directly addresses the user's query.\n"
        "4. Highlight any risks or concerns visible in the data.\n"
        "5. Only reference information that is present in the document - do not fabricate data or URLs."
    ),
    expected_output=(
        "A clear, structured financial analysis report that:\n"
        "- Directly answers the user's query based on document data\n"
        "- Summarizes key financial highlights (revenue, profit, growth trends, etc.)\n"
        "- Identifies notable risks and opportunities from the document\n"
        "- Provides a balanced investment insight section\n"
        "- Includes a disclaimer that this is for informational purposes only\n"
        "- Does NOT include fabricated URLs, made-up statistics, or unsupported claims"
    ),
    agent=financial_analyst,
    tools=[read_data_tool],
    async_execution=False,
)

## Investment analysis task
investment_analysis = Task(
    description=(
        "Based on the financial document, provide a focused investment analysis for: {query}\n"
        "Identify investment strengths and weaknesses supported by actual figures in the document.\n"
        "Recommend a general investment stance (bullish/neutral/bearish) with clear reasoning from the data."
    ),
    expected_output=(
        "An investment analysis that:\n"
        "- References specific financial figures from the document\n"
        "- Outlines key investment drivers and red flags\n"
        "- Provides a reasoned investment stance\n"
        "- Includes appropriate risk disclaimers"
    ),
    agent=financial_analyst,
    tools=[read_data_tool],
    async_execution=False,
)

## Risk assessment task
risk_assessment = Task(
    description=(
        "Perform a risk assessment based on the financial document for query: {query}\n"
        "Identify genuine financial risks such as liquidity, leverage, market exposure, "
        "regulatory risks, and operational concerns visible in the document data."
    ),
    expected_output=(
        "A risk assessment report that:\n"
        "- Lists identified risks with supporting data from the document\n"
        "- Rates risk severity (low/medium/high) with justification\n"
        "- Suggests risk mitigation considerations\n"
        "- Is grounded entirely in the actual document content"
    ),
    agent=financial_analyst,
    tools=[read_data_tool],
    async_execution=False,
)

## Verification task
verification = Task(
    description=(
        "Verify that the uploaded document is a valid financial report.\n"
        "Check that it contains recognizable financial data such as revenue figures, "
        "balance sheet items, income statements, or cash flow data."
    ),
    expected_output=(
        "A verification summary confirming:\n"
        "- Whether the document is a valid financial report\n"
        "- What type of financial document it appears to be\n"
        "- Any data quality issues or concerns noted"
    ),
    agent=financial_analyst,
    tools=[read_data_tool],
    async_execution=False
)
