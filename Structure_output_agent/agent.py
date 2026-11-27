
from typing import Literal
from google.adk.agents.llm_agent import Agent
from pydantic import BaseModel, Field


class Enquiry(BaseModel):
    name: str | None = Field(
        default=None,
        description="Student's full name, properly capitalized."
    )

    email: str | None = Field(
        default=None,
        description="Student's email address exactly as written in the message."
    )

    interested_in: list[
        Literal["GenAI", "Data Science", "MLOps", "Deep Learning", "Other"]
    ] | None = Field(
        default=None,
        description=(
            "Courses the student is interested in. "
            "Normalize course names to the standard categories: "
            "GenAI, Data Science, MLOps, Deep Learning, Other. "
            "Return multiple courses if mentioned. "
            "Return null if no course is mentioned."
        )
    )

    budget_inr: int | None = Field(
        default=None,
        ge=0,
        le=500000,
        description=(
            "Total budget in INR as a plain integer. "
            "Convert 15k to 15000, 1.5L to 150000, "
            "2.5 lakhs to 250000, etc. "
            "Return null if budget is not mentioned."
        )
    )


root_agent = Agent(
    name="enquiry_agent",
    model="gemini-2.5-flash",
    description="Extracts student enquiry details into structured data.",
    instruction="""
    Read the student's message and extract the following details.

    Rules:
    1. Extract the full name and capitalize it properly.
    2. Extract the email exactly as provided.
    3. Normalize course names into the predefined categories.
    4. Return multiple courses when mentioned.
    5. Return null for missing name, email, course or budget.
    6. Convert budget expressions into integer INR values.
    7. Never invent missing information.
    8. Follow the Enquiry output schema.
    """,
    
    output_schema=Enquiry,
    output_key = "enquiry",
)