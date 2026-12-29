from google.adk.agents.llm_agent import Agent
from google.adk.tools import ToolContext

COURSE_FEE = {
    "genai": 4999,
    "google_adk": 2999,
    "machine_learning": 3999,
}

# adding a tools.
def save_course_choice(course: str, tool_context: ToolContext) -> dict:
    """save the course the student wants to take.
    Call this whenever the student chooses a course or changes their choice.
    """
    tool_context.state["selected_course"] = "_".join(course.lower().split())
    return {"status": "saved", "course": course}


def get_fee(tool_context: ToolContext) -> dict:
    """get the fee of the course the student has selected."""
    course = tool_context.state.get("selected_course")
    if course is None:
        return {"status": "error", "message": "No course selected yet."}
    fee = COURSE_FEE.get(course)
    if fee is None:
        return {"status": "error", "message": f"Course '{course}' not found."}
    
    return {"status": "success", "course": course, "fee_inr": fee}


root_agent = Agent(
    model='gemini-2.5-flash',
    name='root_agent',
    description='A helpful assistant for user questions.',
    instruction= """You are my personal AI assistant.My name is {name?}.Greet the student by name and answer their questions.
    
    Explanation level: {mode?}
    if an explanation level is set, explain thing at that level
    
    when student chooses or changes a courses, call save_course_choice.
    when the student ask about the fee, call get_fee.
    keep answers short
    """,
    tools = [save_course_choice, get_fee],
    output_key = 'final_response',        #3. state changes are saved in the state.
)