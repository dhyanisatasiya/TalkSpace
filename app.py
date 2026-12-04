import html
import time
from html.parser import HTMLParser
from pathlib import Path

import requests
import streamlit as st
import streamlit.components.v1 as components


# =========================================================
# PAGE CONFIGURATION
# =========================================================
st.set_page_config(
    page_title="TalkSpace",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =========================================================
# SECRETS
# =========================================================
try:
    API_KEY = st.secrets["FIREBASE_API_KEY"]
    DB_URL = st.secrets["FIREBASE_DATABASE_URL"].rstrip("/")
    CLOUD_NAME = st.secrets["CLOUDINARY_CLOUD_NAME"]
    UPLOAD_PRESET = st.secrets["CLOUDINARY_UPLOAD_PRESET"]
except Exception:
    st.error(
        "Configuration missing. Add Firebase and Cloudinary values "
        "to .streamlit/secrets.toml or Streamlit Cloud Secrets."
    )
    st.stop()


# =========================================================
# TEXT CLEANER
# =========================================================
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


# =========================================================
# FIREBASE AUTH
# =========================================================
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
            "returnSecureToken": True,
        },
        timeout=20,
    )
    data = response.json()

    if response.ok:
        return data

    error = data.get("error", {}).get("message", "Authentication failed")
    readable_errors = {
        "EMAIL_EXISTS": "This email is already registered.",
        "OPERATION_NOT_ALLOWED": "Email/password login is not enabled in Firebase.",
        "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many attempts. Please try again later.",
        "INVALID_LOGIN_CREDENTIALS": "Incorrect email or password.",
        "EMAIL_NOT_FOUND": "No account found with this email.",
        "INVALID_PASSWORD": "Incorrect password.",
        "WEAK_PASSWORD : Password should be at least 6 characters":
            "Password must contain at least 6 characters.",
    }
    raise ValueError(readable_errors.get(error, error))


# =========================================================
# SESSION STATE
# =========================================================
if "user" not in st.session_state:
    st.session_state.user = None


# =========================================================
# STREAMLIT COMPONENT
# =========================================================
CHAT_DIR = Path(__file__).parent / "components" / "chat"

talkspace_chat = components.declare_component(
    "talkspace_chat",
    path=str(CHAT_DIR),
)


# =========================================================
# GLOBAL CSS - REMOVE UNUSED SPACE / STREAMLIT CHROME
# =========================================================
st.markdown(
    """
    <style>
    :root {
        --ts-green: #075e54;
        --ts-green-light: #0b806f;
        --ts-ink: #202c33;
        --ts-muted: #667781;
        --ts-bg: #e9edef;
    }

    html, body, [data-testid="stAppViewContainer"], .stApp {
        background: var(--ts-bg) !important;
        color: var(--ts-ink) !important;
    }

    [data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stStatusWidget"],
    #MainMenu,
    footer,
    [data-testid="stDecoration"] {
        display: none !important;
    }

    [data-testid="stAppViewContainer"] {
        overflow-x: hidden !important;
    }

    .main .block-container {
        max-width: 100% !important;
        padding: 8px 12px 8px !important;
        margin: 0 auto !important;
    }

    /* Login brand card */
    .brand-card {
        width: 100%;
        max-width: 440px;
        margin: 24px auto 14px;
        padding: 24px 20px 19px;
        text-align: center;
        background: #ffffff;
        border: 1px solid #dce5e2;
        border-radius: 20px;
        box-shadow: 0 12px 34px rgba(0, 60, 50, .09);
    }

    .brand-logo {
        width: 62px;
        height: 62px;
        margin: 0 auto 8px;
        display: grid;
        place-items: center;
        border-radius: 20px;
        background: #d9fdd3;
        font-size: 34px;
    }

    .brand-title {
        margin: 4px 0;
        color: #087b68 !important;
        font-size: 34px;
        line-height: 1.2;
        font-weight: 850;
    }

    .brand-subtitle {
        color: #687981 !important;
        font-size: 13px;
        line-height: 1.7;
    }

    /* Login / signup form */
    div[data-testid="stForm"] {
        width: 100%;
        max-width: 440px;
        margin: 0 auto;
        padding: 23px !important;
        background: #ffffff !important;
        border: 1px solid #dce5e2 !important;
        border-radius: 17px !important;
        box-shadow: 0 10px 30px rgba(0, 60, 50, .07);
    }

    .stTextInput label,
    .stRadio label,
    .stRadio [data-testid="stMarkdownContainer"] p {
        color: #263b40 !important;
        font-size: 13px !important;
        font-weight: 700 !important;
    }

    .stTextInput input {
        min-height: 46px !important;
        border: 1px solid #c8d7d3 !important;
        border-radius: 10px !important;
        background: #f8fbfa !important;
        color: #172d32 !important;
        caret-color: #087b68 !important;
    }

    .stTextInput input::placeholder {
        color: #71848a !important;
        opacity: 1 !important;
    }

    .stTextInput input:focus {
        border-color: #07836e !important;
        box-shadow: 0 0 0 2px rgba(7, 131, 110, .13) !important;
    }

    .stButton button,
    .stFormSubmitButton button {
        min-height: 44px !important;
        border: 0 !important;
        border-radius: 10px !important;
        background: #07836e !important;
        color: #ffffff !important;
        font-weight: 750 !important;
        transition: background .18s ease, transform .18s ease !important;
    }

    .stButton button:hover,
    .stFormSubmitButton button:hover {
        background: #066b5b !important;
        color: #ffffff !important;
        transform: translateY(-1px);
    }

    .stButton button p,
    .stFormSubmitButton button p {
        color: #ffffff !important;
    }

    [data-testid="stAlert"] {
        max-width: 440px;
        margin: 10px auto !important;
        border-radius: 10px !important;
    }

    .login-info {
        max-width: 440px;
        margin: 15px auto;
        text-align: center;
        color: #687981 !important;
        font-size: 12px;
        line-height: 1.7;
    }

    /* Keep component centered and remove extra spacing */
    iframe[title="talkspace_chat.talkspace_chat"] {
        display: block;
        width: 100% !important;
        border: 0 !important;
    }

    @media (max-width: 600px) {
        .main .block-container {
            padding: 4px !important;
        }

        .brand-card {
            margin-top: 10px;
            padding: 20px 14px;
        }

        .brand-title {
            font-size: 30px;
        }

        div[data-testid="stForm"] {
            padding: 18px !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# LOGIN / SIGN UP
# =========================================================
if st.session_state.user is None:
    st.markdown(
        """
        <div class="brand-card">
            <div class="brand-logo">💬</div>
            <div class="brand-title">TalkSpace</div>
            <div class="brand-subtitle">
                Connect. Chat. Share.<br>
                Your conversations, your community.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    choice = st.radio(
        "Welcome! Choose your option",
        ["Login", "Sign Up"],
        horizontal=True,
        key="auth_choice",
    )

    with st.form("auth_form", clear_on_submit=False):
        name = ""
        if choice == "Sign Up":
            name = st.text_input(
                "Full Name",
                placeholder="Enter your full name",
                key="signup_name",
            )

        email = st.text_input(
            "Email Address",
            placeholder="Enter your email address",
            key="auth_email",
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
            key="auth_password",
        )

        submitted = st.form_submit_button(
            "Login" if choice == "Login" else "Create Account",
            use_container_width=True,
        )

    if submitted:
        clean_email = email.strip()

        if not clean_email or not password:
            st.error("Please enter your email and password.")
        elif choice == "Sign Up" and not name.strip():
            st.error("Please enter your full name.")
        elif choice == "Sign Up" and len(password) < 6:
            st.error("Password must contain at least 6 characters.")
        else:
            try:
                endpoint = (
                    "signUp"
                    if choice == "Sign Up"
                    else "signInWithPassword"
                )
                result = firebase_auth(endpoint, clean_email, password)

                st.session_state.user = {
                    "uid": result["localId"],
                    "email": result["email"],
                    "name": (
                        name.strip()
                        if choice == "Sign Up"
                        else clean_email.split("@")[0]
                    ),
                    "token": result["idToken"],
                }
                st.rerun()

            except Exception as error:
                st.error(f"Authentication failed: {error}")

    st.markdown(
        """
        <div class="login-info">
            🔒 Secure Login · 💚 Stay Connected<br>
            © 2026 TalkSpace
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# CHAT SCREEN
# =========================================================
else:
    user = st.session_state.user

    # The complete user header, username and logout button are now
    # inside the HTML chat component. No separate Streamlit row.
    # Full-screen chat: prevent the Streamlit page itself from scrolling.
    st.markdown(
        """
        <style>
        html, body, [data-testid="stAppViewContainer"], .stApp,
        [data-testid="stMain"], [data-testid="stMainBlockContainer"] {
            height: 100dvh !important;
            max-height: 100dvh !important;
            overflow: hidden !important;
            overscroll-behavior: none !important;
        }
        .main .block-container, [data-testid="stMainBlockContainer"] {
            height: 100dvh !important;
            max-height: 100dvh !important;
            padding: 0 !important;
            margin: 0 !important;
            overflow: hidden !important;
        }
        iframe[title="talkspace_chat.talkspace_chat"] {
            display: block !important;
            width: 100% !important;
            height: 100dvh !important;
            min-height: 100dvh !important;
            max-height: 100dvh !important;
            border: 0 !important;
            overflow: hidden !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    component_result = talkspace_chat(
        current_uid=user["uid"],
        current_name=user["name"],
        database_url=DB_URL,
        id_token=user["token"],
        cloud_name=CLOUD_NAME,
        upload_preset=UPLOAD_PRESET,
        height=700,
        key="talkspace_chat_component",
    )

    # Only logout returns an action to Streamlit.
    # Sending messages, reactions, edits, deletes, typing and uploads
    # are handled directly by the component and do NOT call st.rerun().
    if isinstance(component_result, dict):
        if component_result.get("action") == "logout":
            st.session_state.user = None
            st.rerun()
