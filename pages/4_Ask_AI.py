"""QuakeMaster - Earthquake AI assistant."""
from app_model.feedback import show_page_feedback
import os
import streamlit as st

from app_model.db import connect_database
from app_model.session import require_login
from app_model.schema import create_chat_table
from app_model.analytics import load_earthquake_data

from app_model.ai import (
    AI_PROVIDER,
    AI_SETTINGS,
    ask_ai,
    create_chart,
    save_chat,
    get_chat_history,
    save_feedback,
    clear_chat_history
)
from app_model.ui import page_header, show_footer

# PAGE CONFIGURATION

st.set_page_config(
    page_title="Ask AI | QuakeMaster",
    page_icon="💬",
    layout="wide"
)

require_login()

username = st.session_state["username"]

page_header("Ask QuakeMaster", "Explore earthquake data through conversation.")


# API KEY

def find_api_key():
    """Retrieve the key from the environment or Streamlit secrets."""

    key = os.environ.get("AI_API_KEY")

    if key:
        return key

    try:

        return st.secrets.get("AI_API_KEY", "")

    except FileNotFoundError:

        return ""


api_key = find_api_key()


# DATABASE

conn = connect_database()

try:

    create_chat_table(conn)

    table = conn.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table'
        AND name = 'records'
    """).fetchone()

    if table is None:

        st.info("Load the earthquake dataset first.")
        st.stop()

    df = load_earthquake_data(conn)


    # SIDEBAR

    st.sidebar.header("AI Assistant")

    st.sidebar.metric(
        "Available records",
        len(df)
    )

    st.sidebar.write(
        "**Provider:** Groq"
    )

    st.sidebar.write(
        "**Model:** GPT-OSS 120B"
    )

    if api_key:

        st.sidebar.success("API key configured")

    else:

        st.sidebar.info("Local statistics mode")

    st.sidebar.divider()

    confirmed = st.sidebar.checkbox(
        "Confirm conversation deletion"
    )

    if st.sidebar.button(
        "Clear chat",
        disabled=not confirmed
    ):

        clear_chat_history(conn, username)

        st.rerun()


    # RETRIEVE CHAT HISTORY

    history = get_chat_history(conn, username)


    # SUGGESTED QUESTIONS

    suggested = None

    if not history:

        st.subheader("What would you like to explore?")

        st.write(
            "Ask questions about earthquake records, "
            "statistics and seismic activity."
        )

        questions = [
            "How many earthquakes are recorded?",
            "What is the strongest recorded earthquake?",
            "What is the average earthquake depth?",
            "What is the average earthquake magnitude?",
            "Show me a graph of earthquake magnitudes",
            "Show earthquake activity over time",
            "Show magnitude versus depth",
            "Show the most recorded locations"
        ]

        left, right = st.columns(2)

        for index, question in enumerate(questions):

            column = left if index % 2 == 0 else right

            if column.button(
                question,
                key=f"suggestion_{index}",
                use_container_width=True
            ):

                suggested = question


    # DISPLAY PREVIOUS MESSAGES

    for chat_id, question, answer, chart, feedback in history:

        with st.chat_message("user"):

            st.write(question)

        with st.chat_message("assistant"):

            st.markdown(answer)

            if chart:

                figure = create_chart(df, chart)

                if figure is not None:

                    st.plotly_chart(
                        figure,
                        use_container_width=True,
                        key=f"chart_{chat_id}"
                    )

                    st.caption(
                        "Chart generated from the current dataset."
                    )

            feedback_key = f"feedback_{chat_id}"

            if feedback_key not in st.session_state:

                st.session_state[feedback_key] = feedback

            rating = st.feedback(
                "thumbs",
                key=feedback_key
            )

            if rating is not None and rating != feedback:

                save_feedback(
                    conn,
                    username,
                    chat_id,
                    rating
                )


    # CHAT INPUT

    typed_question = st.chat_input(
        "Ask a question about earthquakes...",
        max_chars=2000
    )

    question = suggested or typed_question


    # PROCESS QUESTION

    if question:

        question = question.strip()

        if not question:
            st.stop()

        messages = []

        # Send only the three most recent conversations.

        for _, old_question, old_answer, _, _ in history[-3:]:

            messages.append({
                "role": "user",
                "content": old_question
            })

            messages.append({
                "role": "assistant",
                "content": old_answer
            })


        with st.chat_message("user"):

            st.write(question)


        with st.chat_message("assistant"):

            try:

                with st.spinner("Analysing your question..."):

                    result = ask_ai(
                        question,
                        df,
                        api_key,
                        history=messages
                    )

                save_chat(
                    conn,
                    username,
                    question,
                    result["answer"],
                    result["chart"]
                )

                st.rerun()

            except Exception:

                st.error(
                    "The assistant could not answer your question. "
                    "Check your internet connection, API key "
                    "or model configuration and try again."
                )

finally:

    conn.close()


st.caption(
    "AI answers may contain errors. QuakeMaster analyses "
    "historical observations and does not predict earthquakes."
)

show_page_feedback("Ask AI")

show_footer()