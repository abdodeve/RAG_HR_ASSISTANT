"""A Streamlit chat screen for testing the HR assistant API by hand (decision D-015).

Run:  uv run streamlit run src/hr_assistant/ui/streamlit_app.py
The API must be running too (see docs/SETUP.md). This screen only draws widgets: every HTTP
detail is in `hr_assistant.ui.client`, and API keys are read here, on the server side, from
`.env`. They are never written to the page.
"""

import streamlit as st

from hr_assistant.core.settings import load_settings
from hr_assistant.ui import client

START_API_HINT = "Start it with: uvicorn hr_assistant.api.app:create_app --factory --port 8000"


def escape_markdown(text: str) -> str:
    """Show model text as plain text: `$...$` would otherwise be rendered as a formula."""
    return text.replace("$", "\\$")


def new_chat() -> None:
    st.session_state.messages = []


def draw_message(message: dict) -> None:
    with st.chat_message(message["role"]):
        reply: client.ApiReply | None = message.get("reply")
        if reply is None:  # a question typed by the user
            st.markdown(escape_markdown(message["content"]))
            return
        if not reply.ok:
            text = f"{reply.error_code}: {reply.error_message} (request {reply.request_id or '-'})"
            if reply.error_code == "unreachable":
                text += f" {START_API_HINT}"
            st.error(text)
            return
        st.markdown(escape_markdown(reply.answer))
        if reply.refused:
            st.caption(":material/block: Refused: the assistant said it does not know.")
        if reply.sources:
            lines = [
                f"- {escape_markdown(s['file_name'])}, {escape_markdown(s['section'])}, "
                f"{s['location']} (score {s['score']:.2f})"
                for s in reply.sources
            ]
            st.markdown("Sources\n" + "\n".join(lines))
        with st.expander("Details"):
            st.markdown(
                f"- Request ID: `{reply.request_id}`\n"
                f"- Role used: `{message['api_role']}`\n"
                f"- Refused: `{reply.refused}`\n"
                f"- Latency: `{reply.latency_ms} ms`"
            )


settings = load_settings()
keys = client.pick_keys(settings.api_keys)  # {role: key}; the keys are never displayed

st.set_page_config(page_title="HR assistant: test screen")
st.title("HR assistant: test screen")
st.caption(
    "A test tool for the API. Each question is independent: the API has no conversation memory, "
    "so the history below is only for you to read."
)
st.session_state.setdefault("messages", [])

with st.sidebar:
    st.header("Settings")
    api_url = st.text_input("API URL", value=settings.api_url)
    role = st.radio(
        "Role",
        options=sorted(keys),
        help="hr can read sensitive documents (salaries); employee cannot.",
    )
    st.button("New chat", icon=":material/edit_square:", width="stretch", on_click=new_chat)
    if client.check_health(api_url):
        st.success("API is up")
    else:
        st.error(f"API not reachable. {START_API_HINT}")

prompt = None
if keys:
    prompt = st.chat_input("Ask an HR question")
else:
    st.warning("No API key found. Set API_KEYS in .env, for example `API_KEYS=<key>:hr`.")

if prompt:
    with st.spinner("Asking the API..."):
        reply = client.ask_api(api_url, keys[role], prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.messages.append(
        {"role": "assistant", "content": reply.answer, "reply": reply, "api_role": role}
    )

for message in st.session_state.messages:
    draw_message(message)
