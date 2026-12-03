
import streamlit as st
import streamlit.components.v1 as components
import requests
import html
import json
from html.parser import HTMLParser
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="TalkSpace",
    page_icon="💬",
    layout="centered"
)

# ---------------- FIREBASE CONFIG ----------------
API_KEY = st.secrets["FIREBASE_API_KEY"]
DB_URL = st.secrets["FIREBASE_DATABASE_URL"].rstrip("/")


# ---------------- MESSAGE CLEANER ----------------
class PlainTextParser(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"br", "p", "div", "li"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag.lower() in {"p", "div", "li"}:
            self.parts.append("\n")


def clean_message_text(value):

    raw_text = str(value or "")

    for _ in range(3):
        decoded = html.unescape(raw_text)
        if decoded == raw_text:
            break
        raw_text = decoded

    parser = PlainTextParser()
    parser.feed(raw_text)
    parser.close()

    return "".join(parser.parts).strip()


# ---------------- FIREBASE AUTH ----------------
def firebase_auth(endpoint, email, password):

    url = (
        "https://identitytoolkit.googleapis.com/v1/"
        f"accounts:{endpoint}?key={API_KEY}"
    )

    response = requests.post(
        url,
        json={
            "email": email,
            "password": password,
            "returnSecureToken": True
        },
        timeout=15
    )

    data = response.json()

    if response.status_code == 200:
        return data

    error = data.get("error", {}).get("message", "Unknown error")
    raise Exception(error)


# ---------------- FIREBASE DATABASE ----------------
def db_request(method, path, token, **kwargs):

    response = requests.request(
        method,
        f"{DB_URL}/{path}.json",
        params={"auth": token},
        timeout=15,
        **kwargs
    )

    response.raise_for_status()

    return response.json() if response.content else None


def get_messages(token):
    return db_request("GET", "messages", token) or {}


# ---------------- SEND MESSAGE ----------------
def send_message(token, uid, name, message, reply_to=None):

    payload = {
        "uid": uid,
        "name": name,
        "message": message,
        "timestamp": int(datetime.now().timestamp() * 1000)
    }

    if reply_to:
        payload["reply_to"] = {
            "name": reply_to.get("name", "User"),
            "message": reply_to.get("message", "")
        }

    db_request("POST", "messages", token, json=payload)


# ---------------- REPLY FUNCTIONS ----------------
def choose_reply(message_id, msg):

    st.session_state.reply_to = {
        "id": message_id,
        "name": str(msg.get("name", "User")),
        "message": str(msg.get("message", ""))
    }


def cancel_reply():
    st.session_state.reply_to = None


# ---------------- SESSION STATE ----------------
if "user" not in st.session_state:
    st.session_state.user = None

if "reply_to" not in st.session_state:
    st.session_state.reply_to = None


# ---------------- CSS DESIGN ----------------
st.markdown("""
<style>

.stApp {
    background: #efeae2;
    color: #111b21;
}

.main .block-container {
    max-width: 850px;
    padding-top: 1rem;
    padding-bottom: 1rem;
}

p, label, h1, h2, h3, h4 {
    color: #111b21;
}

div[data-testid="stForm"] {
    background: #ffffff;
    padding: 25px;
    border-radius: 15px;
    border: 1px solid #dddddd;
    box-shadow: 0 4px 15px rgba(0,0,0,0.08);
}

.stTextInput label {
    color: #263238 !important;
    font-weight: 600 !important;
}

.stTextInput input {
    background: #ffffff !important;
    color: #111b21 !important;
    border: 1px solid #cfd8dc !important;
    border-radius: 9px !important;
    min-height: 43px;
}

.stButton button,
.stFormSubmitButton button {
    background: #008069 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 9px !important;
    min-height: 38px;
    font-weight: 650 !important;
}

.stButton button p,
.stFormSubmitButton button p {
    color: #ffffff !important;
}

.stButton button:hover,
.stFormSubmitButton button:hover {
    background: #006b5a !important;
}

.stRadio label {
    color: #263238 !important;
}

.brand-logo {
    font-size: 55px;
    text-align: center;
}

.brand-title {
    text-align: center;
    color: #008069 !important;
    font-size: 40px;
    font-weight: 850;
    margin: 0;
}

.brand-subtitle {
    text-align: center;
    color: #667781 !important;
    font-size: 14px;
    line-height: 1.8;
    margin-bottom: 25px;
}

.login-info {
    text-align: center;
    color: #667781 !important;
    font-size: 12px;
    margin-top: 22px;
}

.navbar {
    background: #075e54;
    padding: 15px 18px;
    border-radius: 12px 12px 0 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    box-shadow: 0 3px 10px rgba(0,0,0,0.15);
}

.nav-left {
    display: flex;
    align-items: center;
    gap: 12px;
}

.nav-logo {
    width: 46px;
    height: 46px;
    border-radius: 50%;
    background: #d9fdd3;
    color: #075e54 !important;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 25px;
}

.nav-title {
    color: #ffffff !important;
    font-size: 21px;
    font-weight: 800;
    margin: 0;
}

.nav-status {
    color: #d9fdd3 !important;
    font-size: 12px;
    margin-top: 3px;
}

.nav-right {
    text-align: right;
    color: #ffffff !important;
    font-size: 13px;
}

.reply-quote {
    border-left: 4px solid #075eaa;
    background: #164f86;
    padding: 8px 10px;
    border-radius: 7px;
    margin-bottom: 7px;
}

.reply-quote-name {
    color: #ffffff !important;
    font-size: 12px;
    font-weight: 800;
    margin-bottom: 3px;
}

.reply-quote-text {
    color: #ffffff !important;
    font-size: 13px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.reply-compose-preview {
    background: #164f86;
    border-left: 5px solid #0b2f52;
    border-radius: 9px;
    padding: 10px 13px;
    margin: 8px 0;
}

.reply-compose-title {
    color: #ffffff !important;
    font-size: 13px;
    font-weight: 800;
    margin-bottom: 4px;
}

.reply-compose-text {
    color: #ffffff !important;
    font-size: 13px;
    line-height: 1.5;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
}

.empty-chat {
    text-align: center;
    margin: 70px auto;
    color: #54656f;
}

[data-testid="stChatInput"] {
    background: #f0f2f5;
    padding: 10px;
    border-radius: 0 0 12px 12px;
}

[data-testid="stChatInput"] textarea {
    background: #ffffff !important;
    color: #111b21 !important;
    border: 1px solid #d9dfe3 !important;
    border-radius: 25px !important;
    padding: 12px 15px !important;
}

[data-testid="stChatInput"] textarea::placeholder {
    color: #8696a0 !important;
}

@media(max-width: 600px) {
    .main .block-container {
        padding: 8px;
    }

    .navbar {
        padding: 12px;
    }

    .nav-title {
        font-size: 18px;
    }

    .nav-right {
        font-size: 11px;
    }

    .brand-title {
        font-size: 34px;
    }
}

</style>
""", unsafe_allow_html=True)


# ---------------- LOGIN / SIGNUP ----------------
if st.session_state.user is None:

    st.html("""
    <div style="padding:20px 0;">
        <div class="brand-logo">💬</div>
        <div class="brand-title">TalkSpace</div>
        <div class="brand-subtitle">
            Connect. Chat. Share.<br>
            Your conversations, your community.
        </div>
    </div>
    """)

    choice = st.radio(
        "Welcome! Choose your option",
        ["Login", "Sign Up"],
        horizontal=True
    )

    with st.form("auth_form"):

        name = ""

        if choice == "Sign Up":
            name = st.text_input(
                "Full Name",
                placeholder="Enter your name"
            )

        email = st.text_input(
            "Email Address",
            placeholder="Enter your email"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password"
        )

        submit = st.form_submit_button(
            "Login" if choice == "Login" else "Create Account",
            use_container_width=True
        )

        if submit:

            if not email.strip() or not password:
                st.error("Please enter email and password.")

            elif choice == "Sign Up" and not name.strip():
                st.error("Please enter your name.")

            elif choice == "Sign Up" and len(password) < 6:
                st.error("Password must contain at least 6 characters.")

            else:

                try:

                    if choice == "Sign Up":
                        result = firebase_auth(
                            "signUp",
                            email.strip(),
                            password
                        )
                    else:
                        result = firebase_auth(
                            "signInWithPassword",
                            email.strip(),
                            password
                        )

                    st.session_state.user = {
                        "uid": result["localId"],
                        "email": result["email"],
                        "name": (
                            name.strip()
                            if choice == "Sign Up"
                            else result["email"].split("@")[0]
                        ),
                        "token": result["idToken"]
                    }

                    st.rerun()

                except Exception as e:
                    st.error(f"Authentication failed: {e}")

    st.html("""
    <div class="login-info">
        🔒 Secure Login · 💚 Stay Connected<br><br>
        © 2026 TalkSpace
    </div>
    """)


# ---------------- CHAT SCREEN ----------------
else:

    user = st.session_state.user

    # ---------------- NAVBAR ----------------
    safe_username = html.escape(user["name"])

    st.html(f"""
    <div class="navbar">
        <div class="nav-left">
            <div class="nav-logo">💬</div>
            <div>
                <div class="nav-title">TalkSpace</div>
                <div class="nav-status">● Online · Public Group</div>
            </div>
        </div>

        <div class="nav-right">
            👤 {safe_username}
        </div>
    </div>
    """)

    col1, col2 = st.columns([3, 1])

    with col1:
        st.caption("Welcome to your conversation")

    with col2:
        if st.button("Logout", use_container_width=True):
            st.session_state.user = None
            st.session_state.reply_to = None
            st.rerun()

    # ---------------- AUTO REFRESH ----------------
    st_autorefresh(interval=3000, key="talkspace_refresh")

    # ---------------- LOAD MESSAGES ----------------
    try:

        messages = get_messages(user["token"])

        if messages:

            sorted_messages = sorted(
                messages.items(),
                key=lambda item: (
                    item[1].get("timestamp", 0)
                    if isinstance(item[1], dict)
                    else 0
                )
            )

            # Create safe HTML message list
            message_blocks = []

            for message_id, msg in sorted_messages:

                if not isinstance(msg, dict):
                    continue

                is_me = msg.get("uid") == user["uid"]

                side_class = "mine" if is_me else "theirs"

                sender = html.escape(
                    str(msg.get("name", "User"))
                )

                message_text = html.escape(
                    clean_message_text(msg.get("message", ""))
                )

                timestamp = msg.get("timestamp", 0)

                try:
                    time_text = datetime.fromtimestamp(
                        timestamp / 1000
                    ).strftime("%I:%M %p")
                except (ValueError, TypeError, OSError):
                    time_text = ""

                reply_html = ""

                original = msg.get("reply_to")

                if isinstance(original, dict):

                    quoted_name = html.escape(
                        str(original.get("name", "User"))
                    )

                    quoted_message = html.escape(
                        clean_message_text(
                            original.get("message", "")
                        )
                    )

                    reply_html = f"""
                    <div class="reply-quote">
                        <div class="reply-quote-name">{quoted_name}</div>
                        <div class="reply-quote-text">{quoted_message}</div>
                    </div>
                    """

                sender_html = (
                    ""
                    if is_me
                    else f'<div class="sender">{sender}</div>'
                )

                # The reply button is positioned beside the bubble
                message_blocks.append(f"""
                <div class="message-row {side_class}">
                    <div class="message-wrap">
                        <div class="message">
                            {sender_html}
                            {reply_html}
                            <div class="message-text">{message_text}</div>
                            <div class="time">{html.escape(time_text)}</div>
                        </div>

                        <button
                            class="reply-hover"
                            title="Reply"
                            onclick="sendReply('{html.escape(str(message_id), quote=True)}')"
                        >↩</button>
                    </div>
                </div>
                """)

            # HTML + CSS + JavaScript chat renderer
            chat_html = """
            <style>
                * {
                    box-sizing: border-box;
                }

                body {
                    margin: 0;
                    padding: 0;
                    background: transparent;
                    font-family: Arial, sans-serif;
                }

                .chat-container {
                    width: 100%;
                    padding: 5px 3px 15px;
                }

                .message-row {
                    display: flex;
                    width: 100%;
                    margin: 10px 0;
                }

                .message-row.mine {
                    justify-content: flex-end;
                }

                .message-row.theirs {
                    justify-content: flex-start;
                }

                .message-wrap {
                    position: relative;
                    display: flex;
                    align-items: center;
                    gap: 8px;
                    max-width: 85%;
                }

                .mine .message-wrap {
                    flex-direction: row-reverse;
                }

                .message {
                    min-width: 110px;
                    max-width: 100%;
                    padding: 8px 11px 6px;
                    border-radius: 9px;
                    overflow-wrap: anywhere;
                    box-shadow: 0 1px 2px rgba(0,0,0,0.12);
                }

                .mine .message {
                    background: #d9fdd3;
                    border-top-right-radius: 2px;
                }

                .theirs .message {
                    background: #ffffff;
                    border-top-left-radius: 2px;
                }

                .sender {
                    color: #008069;
                    font-size: 12px;
                    font-weight: 750;
                    margin-bottom: 4px;
                }

                .message-text {
                    color: #111b21;
                    font-size: 14px;
                    line-height: 1.5;
                    white-space: pre-wrap;
                    overflow-wrap: anywhere;
                }

                .time {
                    color: #667781;
                    font-size: 10px;
                    text-align: right;
                    margin-top: 4px;
                }

                .reply-quote {
                    border-left: 4px solid #075eaa;
                    background: #164f86;
                    padding: 8px 10px;
                    border-radius: 7px;
                    margin-bottom: 7px;
                }

                .reply-quote-name {
                    color: white;
                    font-size: 12px;
                    font-weight: 800;
                    margin-bottom: 3px;
                }

                .reply-quote-text {
                    color: white;
                    font-size: 13px;
                    white-space: pre-wrap;
                    overflow-wrap: anywhere;
                }

                .reply-hover {
                    width: 34px;
                    height: 34px;
                    min-width: 34px;
                    border: 1px solid #d9dfe3;
                    border-radius: 50%;
                    background: #ffffff;
                    color: #075e54;
                    font-size: 19px;
                    cursor: pointer;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    opacity: 0;
                    visibility: hidden;
                    transform: scale(0.8);
                    transition: all 0.18s ease;
                    box-shadow: 0 2px 5px rgba(0,0,0,0.12);
                }

                .message-wrap:hover .reply-hover {
                    opacity: 1;
                    visibility: visible;
                    transform: scale(1);
                }

                .reply-hover:hover {
                    background: #d9fdd3;
                    transform: scale(1.08);
                }

                @media (hover: none) {
                    .reply-hover {
                        opacity: 1;
                        visibility: visible;
                        transform: scale(1);
                    }
                }
            </style>

            <div class="chat-container">
            """

            chat_html += "".join(message_blocks)

            chat_html += """
            </div>

            <script>
                function sendReply(messageId) {
                    const url = new URL(window.parent.location.href);
                    url.searchParams.set("reply_message", messageId);
                    window.parent.history.replaceState({}, "", url);
                    window.parent.location.reload();
                }
            </script>
            """

            components.html(
                chat_html,
                height=max(180, min(650, len(message_blocks) * 105 + 30)),
                scrolling=True
            )

            # Read reply selection from URL
            # Streamlit reruns after page reload
            query_params = st.query_params
            selected_reply_id = query_params.get("reply_message")

            if selected_reply_id:

                selected_msg = messages.get(selected_reply_id)

                if isinstance(selected_msg, dict):
                    choose_reply(selected_reply_id, selected_msg)

                del st.query_params["reply_message"]
                st.rerun()

        else:

            st.html("""
            <div class="empty-chat">
                🔒 Start your conversation!
            </div>
            """)

    except Exception as e:
        st.error(f"Could not load messages: {e}")

    # ---------------- REPLY PREVIEW ----------------
    reply_to = st.session_state.get("reply_to")

    if reply_to:

        preview = clean_message_text(
            reply_to.get("message", "")
        )

        reply_name = html.escape(
            str(reply_to.get("name", "User"))
        )

        reply_preview = html.escape(preview[:120])

        st.html(f"""
        <div class="reply-compose-preview">
            <div class="reply-compose-title">
                ↩ Replying to {reply_name}
            </div>
            <div class="reply-compose-text">
                {reply_preview}
            </div>
        </div>
        """)

        st.button(
            "✕ Cancel reply",
            on_click=cancel_reply
        )

    # ---------------- CHAT INPUT ----------------
    new_message = st.chat_input("Type a message...")

    if new_message and new_message.strip():

        try:

            send_message(
                user["token"],
                user["uid"],
                user["name"],
                new_message.strip(),
                st.session_state.get("reply_to")
            )

            st.session_state.reply_to = None

            st.rerun()

        except Exception as e:
            st.error(f"Message could not be sent: {e}")
