
# ************************************************************
# IMPORT LIBRARIES
# ************************************************************

import asyncio
import threading

from dotenv import load_dotenv
from google.genai import errors, types

from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService

from chatbot_agent.agent import root_agent


# ************************************************************
# LOAD ENVIRONMENT VARIABLES
# ************************************************************

# Load API key and other environment variables from .env
load_dotenv()


# ************************************************************
# ASYNC EVENT LOOP MANAGER
# ************************************************************

# Create one persistent event loop
_background_loop = asyncio.new_event_loop()

# Event to confirm that the background loop has started
_loop_started = threading.Event()


def _start_background_loop():

    # Set the event loop for this background thread
    asyncio.set_event_loop(_background_loop)

    # Confirm that the loop is ready
    _loop_started.set()

    # Keep the event loop running
    _background_loop.run_forever()


# Start the event loop in a background thread
_loop_thread = threading.Thread(
    target=_start_background_loop,
    daemon=True
)

_loop_thread.start()

# Wait until the background loop is ready
_loop_started.wait()


# ************************************************************
# EXECUTE ASYNCHRONOUS OPERATIONS
# ************************************************************

def run_async(coroutine):
    """
    Execute an asynchronous operation on the persistent loop.

    This allows synchronous Streamlit functions to call
    asynchronous database methods safely and consistently.
    """

    future = asyncio.run_coroutine_threadsafe(
        coroutine,
        _background_loop
    )

    return future.result()


# ************************************************************
# APPLICATION CONFIGURATION
# ************************************************************

APP_NAME = "chatbot_agent"


# ************************************************************
# SESSION SERVICE
# ************************************************************

# SQLite database stores all chat sessions and events.
session_service = DatabaseSessionService(
    db_url="sqlite+aiosqlite:///./sessions.db"
)


# ************************************************************
# RUNNER
# ************************************************************

# Runner connects the agent with the session service.
# It manages agent execution and conversation events.
runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service
)


# ************************************************************
# 1. CREATE SESSION
# ************************************************************

def create_session(user_id: str) -> str:
    """
    Create a new chat session for a user.

    Args:
        user_id: Unique ID identifying the user.

    Returns:
        Newly created session ID.
    """

    session = run_async(
        session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id
        )
    )

    return session.id


# ************************************************************
# 2. GET SESSION
# ************************************************************

def get_session(user_id: str, session_id: str):
    """
    Retrieve an existing session.

    Returns:
        Session object if found, otherwise None.
    """

    session = run_async(
        session_service.get_session(
            app_name=APP_NAME,
            user_id=user_id,
            session_id=session_id
        )
    )

    return session


# ************************************************************
# 3. SEND MESSAGE TO GEMINI
# ************************************************************

def send_message(
    user_id: str,
    session_id: str,
    text: str
) -> str:
    """
    Send a user message to the ADK agent
    and return the final response.
    """

    # Convert user input into ADK message format
    message = types.Content(
        role="user",
        parts=[types.Part(text=text)]
    )

    try:

        reply = ""

        # Run the agent synchronously
        # Runner automatically stores conversation events
        for event in runner.run(
            user_id=user_id,
            session_id=session_id,
            new_message=message
        ):

            # Capture the final response
            if event.is_final_response():
                reply = _event_text(event)

        return reply or "The agent did not return a text response."

    except errors.ServerError as e:

        # Handle temporary Gemini server errors
        if getattr(e, "code", None) in (500, 502, 503, 504):

            return (
                "Gemini is temporarily unavailable. "
                "Please wait a few seconds and try again."
            )

        return f"Gemini server error: {e}"

    except errors.ClientError as e:

        # Handle client-side API errors
        return f"Gemini client error: {e}"

    except Exception as e:

        # Handle unexpected application errors
        return f"Unexpected error: {e}"


# ************************************************************
# 4. GET CHAT MESSAGES
# ************************************************************

def get_messages(user_id: str, session_id: str):
    """
    Retrieve all messages from a chat session.
    """

    # Get the requested session
    session = get_session(user_id, session_id)

    # Return an empty list if session does not exist
    if session is None:
        return []

    messages = []

    # Read all conversation events
    for event in session.events:

        # Skip events without content
        if not event.content:
            continue

        content = _event_text(event)

        # Skip events without text
        if not content:
            continue

        # Identify message role
        role = (
            "user"
            if event.author == "user"
            else "assistant"
        )

        messages.append({
            "role": role,
            "content": content
        })

    return messages


# ************************************************************
# 5. LIST SESSIONS
# ************************************************************

def list_sessions(user_id: str) -> list[dict]:
    """
    List all sessions belonging to a user.

    Returns:
        List containing session IDs and chat titles.
    """

    # Retrieve all sessions for this user
    response = run_async(
        session_service.list_sessions(
            app_name=APP_NAME,
            user_id=user_id
        )
    )

    # Sort sessions by latest update time
    sessions = sorted(
        response.sessions,
        key=lambda s: s.last_update_time or 0,
        reverse=True
    )

    result = []

    # Build a title for each session
    for session in sessions:

        messages = get_messages(
            user_id,
            session.id
        )

        # Use the first user message as the chat title
        first_user_message = next(
            (
                message["content"]
                for message in messages
                if message["role"] == "user"
            ),
            None
        )

        title = (
            first_user_message[:40]
            if first_user_message
            else "New chat"
        )

        result.append({
            "id": session.id,
            "title": title
        })

    return result


# ************************************************************
# 6. DELETE SESSION
# ************************************************************

def delete_session(user_id: str, session_id: str) -> None:
    """
    Delete a specific chat session from the database.
    """

    run_async(
        session_service.delete_session(
            app_name=APP_NAME,
            user_id=user_id,
            session_id=session_id
        )
    )

    print(
        f"Session deleted successfully: {session_id}"
    )


# ************************************************************
# 7. APPEND EVENT
# ************************************************************

async def _append_event_async(
    user_id: str,
    session_id: str,
    event
):
    """
    Retrieve a session and append an event asynchronously.
    """

    # Retrieve session on the persistent event loop
    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=user_id,
        session_id=session_id
    )

    if session is None:
        raise ValueError(
            f"Session not found: {session_id}"
        )

    # Append the event
    await session_service.append_event(
        session=session,
        event=event
    )


def append_event(
    user_id: str,
    session_id: str,
    event
) -> None:
    """
    Manually append an event to an existing session.

    Note:
        Runner automatically saves events generated during
        normal agent execution. Do not append those events again.
    """

    run_async(
        _append_event_async(
            user_id,
            session_id,
            event
        )
    )

    print(
        f"Event appended successfully: {session_id}"
    )


# ************************************************************
# 8. EXTRACT TEXT FROM AGENT EVENT
# ************************************************************

def _event_text(event):
    """
    Extract readable text from an ADK event.
    """

    # Check whether event contains content
    if not event.content:
        return ""

    # Check whether content contains parts
    if not event.content.parts:
        return ""

    # Extract all available text parts
    return "".join(
        part.text
        for part in event.content.parts
        if part.text
    )


# ************************************************************
# END OF CHAT SERVICE
# ************************************************************
