
import streamlit as st
import chat_service


# ************************************************************
# APPLICATION CONFIGURATION
# ************************************************************

USER_ID = "nitish"

st.set_page_config(
    page_title="Personal Assistant",
    page_icon="🎓",
    layout="wide"
)


# ************************************************************
# STREAMLIT SESSION STATE
# ************************************************************

# Store the currently selected ADK session ID.
if "session_id" not in st.session_state:
    st.session_state.session_id = None


# ************************************************************
# SIDEBAR: SESSION MANAGEMENT
# ************************************************************

with st.sidebar:

    st.title("🎓 Personal Assistant")
    st.caption(f"Logged in as: {USER_ID}")

    # --------------------------------------------------------
    # CREATE NEW CHAT
    # --------------------------------------------------------

    if st.button(
        "➕ New Chat",
        use_container_width=True
    ):

        # Create a new session in the SQLite database.
        st.session_state.session_id = (
            chat_service.create_session(USER_ID)
        )

        st.rerun()

    st.divider()

    st.subheader("💬 Your Chats")

    # --------------------------------------------------------
    # LIST EXISTING CHAT SESSIONS
    # --------------------------------------------------------

    sessions = chat_service.list_sessions(USER_ID)

    if not sessions:

        st.caption("No previous chats available.")

    else:

        for session in sessions:

            # Check whether this session is currently active.
            is_active = (
                session["id"] == st.session_state.session_id
            )

            # Display session as a clickable button.
            if st.button(
                session["title"],
                key=f"chat_{session['id']}",
                use_container_width=True,
                type="primary" if is_active else "secondary"
            ):

                # Switch to the selected conversation.
                st.session_state.session_id = session["id"]

                st.rerun()

    st.divider()

    # --------------------------------------------------------
    # DELETE CURRENT CHAT
    # --------------------------------------------------------

    if st.session_state.session_id is not None:

        if st.button(
            "🗑️ Delete Current Chat",
            use_container_width=True,
            type="secondary"
        ):

            # Delete selected session from SQLite.
            chat_service.delete_session(
                USER_ID,
                st.session_state.session_id
            )

            # Clear the selected session.
            st.session_state.session_id = None

            st.rerun()


# ************************************************************
# MAIN CHAT AREA
# ************************************************************

st.title("Personal Assistant")

# Get the currently selected session ID.
session_id = st.session_state.session_id


# ************************************************************
# DISPLAY CHAT HISTORY
# ************************************************************

if session_id is None:

    st.info(
        "Start a new chat or select an existing conversation "
        "from the sidebar."
    )

else:

    # Retrieve messages from the selected session.
    messages = chat_service.get_messages(
        USER_ID,
        session_id
    )

    # Display previous conversation messages.
    for msg in messages:

        with st.chat_message(msg["role"]):

            # IMPORTANT:
            # chat_service.py returns "content", not "text".
            st.markdown(msg["content"])


# ************************************************************
# CHAT INPUT
# ************************************************************

prompt = st.chat_input("Type your message...")


if prompt:

    # --------------------------------------------------------
    # CREATE SESSION IF NONE IS SELECTED
    # --------------------------------------------------------

    if session_id is None:

        session_id = chat_service.create_session(USER_ID)

        st.session_state.session_id = session_id

    # --------------------------------------------------------
    # DISPLAY USER MESSAGE
    # --------------------------------------------------------

    with st.chat_message("user"):

        st.markdown(prompt)

    # --------------------------------------------------------
    # SEND MESSAGE TO GOOGLE ADK AGENT
    # --------------------------------------------------------

    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            reply = chat_service.send_message(
                USER_ID,
                session_id,
                prompt
            )

        st.markdown(reply)

    # --------------------------------------------------------
    # REFRESH CHAT HISTORY AND SIDEBAR
    # --------------------------------------------------------

    st.rerun()
