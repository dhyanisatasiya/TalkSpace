
import streamlit as st
import streamlit.components.v1 as components
import requests
import html
import time
from html.parser import HTMLParser
from pathlib import Path
from streamlit_autorefresh import st_autorefresh

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="TalkSpace",
    page_icon="💬",
    layout="centered"
)

# ---------------- CONFIG ----------------
API_KEY = st.secrets["FIREBASE_API_KEY"]
DB_URL = st.secrets["FIREBASE_DATABASE_URL"].rstrip("/")
CLOUD_NAME = st.secrets["CLOUDINARY_CLOUD_NAME"]
UPLOAD_PRESET = st.secrets["CLOUDINARY_UPLOAD_PRESET"]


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
    raw = str(value or "")

    for _ in range(3):
        decoded = html.unescape(raw)
        if decoded == raw:
            break
        raw = decoded

    parser = PlainTextParser()
    parser.feed(raw)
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
        timeout=20
    )

    data = response.json()

    if response.status_code == 200:
        return data

    error = data.get("error", {}).get(
        "message", "Authentication failed"
    )

    raise Exception(error)


# ---------------- FIREBASE DATABASE ----------------
def db_request(method, path, token, **kwargs):

    response = requests.request(
        method,
        f"{DB_URL}/{path}.json",
        params={"auth": token},
        timeout=20,
        **kwargs
    )

    response.raise_for_status()

    return response.json() if response.content else None


# ---------------- GET MESSAGES ----------------
def get_messages(token):

    data = db_request(
        "GET",
        "messages",
        token
    )

    return data if isinstance(data, dict) else {}


# ---------------- SEND MESSAGE ----------------
def send_message(
    token,
    uid,
    name,
    message,
    reply_to=None,
    media=None
):

    payload = {
        "uid": uid,
        "name": name,
        "message": message or "",
        "timestamp": int(time.time() * 1000),
        "reactions": {},
        "read_by": {
            uid: True
        }
    }

    if reply_to:
        payload["reply_to"] = {
            "id": reply_to.get("id", ""),
            "name": reply_to.get("name", "User"),
            "message": reply_to.get("message", "")
        }

    if media:
        payload["media"] = media

    db_request(
        "POST",
        "messages",
        token,
        json=payload
    )


# ---------------- UPDATE MESSAGE ----------------
def update_message(token, message_id, data):

    db_request(
        "PATCH",
        f"messages/{message_id}",
        token,
        json=data
    )


# ---------------- DELETE MESSAGE ----------------
def delete_message(token, message_id):

    db_request(
        "DELETE",
        f"messages/{message_id}",
        token
    )


# ---------------- TYPING STATUS ----------------
def set_typing(token, uid, name, typing):

    if typing:

        payload = {
            "name": name,
            "timestamp": int(time.time() * 1000)
        }

        db_request(
            "PUT",
            f"typing/{uid}",
            token,
            json=payload
        )

    else:

        db_request(
            "DELETE",
            f"typing/{uid}",
            token
        )


def get_typing_users(token, current_uid):

    data = db_request(
        "GET",
        "typing",
        token
    ) or {}

    now = int(time.time() * 1000)
    users = []

    if isinstance(data, dict):

        for uid, value in data.items():

            if uid == current_uid:
                continue

            if not isinstance(value, dict):
                continue

            timestamp = int(value.get("timestamp", 0))

            if now - timestamp < 5000:
                users.append(
                    value.get("name", "Someone")
                )

    return users


# ---------------- READ STATUS ----------------
def mark_messages_read(token, messages, uid):

    for message_id, message in messages.items():

        if not isinstance(message, dict):
            continue

        if message.get("uid") == uid:
            continue

        read_by = message.get("read_by", {})

        if not isinstance(read_by, dict):
            read_by = {}

        if not read_by.get(uid):

            update_message(
                token,
                message_id,
                {
                    "read_by": {
                        uid: True
                    }
                }
            )


# ---------------- SESSION STATE ----------------
if "user" not in st.session_state:
    st.session_state.user = None

if "reply_to" not in st.session_state:
    st.session_state.reply_to = None

if "last_action_id" not in st.session_state:
    st.session_state.last_action_id = None


# ---------------- CUSTOM COMPONENT ----------------
chat_component = components.declare_component(
    "talkspace_chat",
    path=str(
        Path(__file__).parent /
        "components" /
        "chat"
    )
)


# ---------------- CSS ----------------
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

/* Hide Streamlit status indicator */
[data-testid="stStatusWidget"] {
    display: none !important;
}

/* Avoid unnecessary loading animations */
.stApp {
    transition: none !important;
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


# ==================================================
# LOGIN / SIGNUP
# ==================================================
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

                    endpoint = (
                        "signUp"
                        if choice == "Sign Up"
                        else "signInWithPassword"
                    )

                    result = firebase_auth(
                        endpoint,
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
        🔒 Secure Login · 💚 Stay Connected
        <br><br>
        © 2026 TalkSpace
    </div>
    """)


# ==================================================
# CHAT SCREEN
# ==================================================
else:

    user = st.session_state.user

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
        <div class="nav-right">👤 {safe_username}</div>
    </div>
    """)

    col1, col2 = st.columns([3, 1])

    with col1:
        st.caption("Welcome to your conversation")

    with col2:

        if st.button("Logout", use_container_width=True):

            try:
                set_typing(
                    user["token"],
                    user["uid"],
                    user["name"],
                    False
                )
            except Exception:
                pass

            st.session_state.user = None
            st.session_state.reply_to = None
            st.session_state.last_action_id = None

            st.rerun()

    # ---------------- AUTO REFRESH ----------------
    st_autorefresh(
        interval=5000,
        key="talkspace_refresh"
    )

    # ---------------- LOAD CHAT ----------------
    try:

        messages = get_messages(user["token"])

        # Read status
        try:
            mark_messages_read(
                user["token"],
                messages,
                user["uid"]
            )
        except Exception:
            pass

        typing_users = get_typing_users(
            user["token"],
            user["uid"]
        )

        # ---------------- CUSTOM COMPONENT ----------------
        result = chat_component(
            messages=messages,
            current_uid=user["uid"],
            current_name=user["name"],
            cloud_name=CLOUD_NAME,
            upload_preset=UPLOAD_PRESET,
            typing_users=typing_users,
            key="talkspace_chat_component"
        )

        # ---------------- COMPONENT ACTIONS ----------------
        if isinstance(result, dict):

            action_id = result.get("action_id")

            if action_id and action_id != st.session_state.last_action_id:

                st.session_state.last_action_id = action_id

                action = result.get("action")

                if action == "send":

                    message = clean_message_text(
                        result.get("message", "")
                    )

                    if message:

                        send_message(
                            user["token"],
                            user["uid"],
                            user["name"],
                            message,
                            st.session_state.reply_to
                        )

                        st.session_state.reply_to = None

                        set_typing(
                            user["token"],
                            user["uid"],
                            user["name"],
                            False
                        )

                        st.rerun()

                elif action == "reply":

                    message_id = result.get("message_id")
                    selected = messages.get(message_id)

                    if isinstance(selected, dict):

                        st.session_state.reply_to = {
                            "id": message_id,
                            "name": selected.get("name", "User"),
                            "message": selected.get("message", "")
                        }

                        st.rerun()

                elif action == "media":

                    media = result.get("media", {})

                    if isinstance(media, dict) and media.get("url"):

                        send_message(
                            user["token"],
                            user["uid"],
                            user["name"],
                            result.get("caption", ""),
                            st.session_state.reply_to,
                            media
                        )

                        st.session_state.reply_to = None
                        st.rerun()

                elif action == "react":

                    message_id = result.get("message_id")
                    emoji = result.get("emoji")
                    selected = messages.get(message_id, {})

                    if (
                        isinstance(selected, dict)
                        and message_id
                        and emoji
                    ):

                        update_message(
                            user["token"],
                            message_id,
                            {
                                "reactions": {
                                    user["uid"]: emoji
                                }
                            }
                        )

                        st.rerun()

                elif action == "delete":

                    message_id = result.get("message_id")
                    selected = messages.get(message_id, {})

                    if (
                        isinstance(selected, dict)
                        and selected.get("uid") == user["uid"]
                    ):

                        delete_message(
                            user["token"],
                            message_id
                        )

                        st.rerun()

                elif action == "edit":

                    message_id = result.get("message_id")

                    new_message = clean_message_text(
                        result.get("message", "")
                    )

                    selected = messages.get(message_id, {})

                    if (
                        isinstance(selected, dict)
                        and selected.get("uid") == user["uid"]
                        and new_message
                    ):

                        update_message(
                            user["token"],
                            message_id,
                            {
                                "message": new_message,
                                "edited": True
                            }
                        )

                        st.rerun()

                elif action == "typing":

                    set_typing(
                        user["token"],
                        user["uid"],
                        user["name"],
                        bool(result.get("typing"))
                    )

    except Exception as e:
        st.error(f"Could not load chat: {e}")

    # ---------------- REPLY PREVIEW ----------------
    reply_to = st.session_state.get("reply_to")

    if reply_to:

        reply_name = html.escape(
            str(reply_to.get("name", "User"))
        )

        reply_message = html.escape(
            clean_message_text(
                reply_to.get("message", "")
            )[:120]
        )

        st.html(f"""
        <div class="reply-compose-preview">
            <div class="reply-compose-title">
                ↩ Replying to {reply_name}
            </div>
            <div class="reply-compose-text">
                {reply_message}
            </div>
        </div>
        """)

        if st.button("✕ Cancel reply"):
            st.session_state.reply_to = None
            st.rerun()
