from google.adk.agents.llm_agent import Agent

root_agent = Agent(
    model='gemini-2.5-flash',
    name='root_agent',
    description='A simple general-purpose chatbot',
    instruction='You are a friendly, helpful assistant.'
                'Use the get_weather tool when the user asks about the weather.',
)
