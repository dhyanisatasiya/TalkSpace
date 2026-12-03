
import streamlit as st
import requests
import html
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


# ---------------- FIREBASE AUTH ----------------
def firebase_auth(endpoint, email, password):
    url = (
        f"https://identitytoolkit.googleapis.com/v1/"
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


# ---------------- DATABASE ----------------
def get_messages(token):
    response = requests.get(
        f"{DB_URL}/messages.json",
        params={"auth": token},
        timeout=15
    )
    response.raise_for_status()
    return response.json() or {}


def send_message(token, uid, name, message):
    response = requests.post(
        f"{DB_URL}/messages.json",
        params={"auth": token},
        json={
            "uid": uid,
            "name": name,
            "message": message,
            "timestamp": int(datetime.now().timestamp() * 1000)
        },
        timeout=15
    )
    response.raise_for_status()


# ---------------- SESSION ----------------
if "user" not in st.session_state:
    st.session_state.user = None


# ---------------- WHATSAPP CSS ----------------
st.markdown("""
<style>

/* APP BACKGROUND */
.stApp {
    background: #efeae2;
    color: #111b21;
}

.main .block-container {
    max-width: 850px;
    padding-top: 1rem;
    padding-bottom: 1rem;
}

/* GENERAL TEXT */
p, label, h1, h2, h3, h4 {
    color: #111b21;
}

/* DARK BACKGROUND TEXT */
.dark-section,
.dark-section p,
.dark-section h1,
.dark-section h2,
.dark-section span {
    color: #ffffff !important;
}

/* LOGIN FORM */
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

.stTextInput input::placeholder {
    color: #8696a0 !important;
}

/* BUTTONS */
.stButton button,
.stFormSubmitButton button {
    background: #008069 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 9px !important;
    min-height: 42px;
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

/* RADIO */
.stRadio label {
    color: #263238 !important;
}

/* LOGIN BRAND */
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

/* ---------------- NAVBAR ---------------- */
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

/* CHAT BACKGROUND */
.chat-area {
    background-color: #efeae2;
    background-image: radial-gradient(
        rgba(0,0,0,0.035) 1px,
        transparent 1px
    );
    background-size: 18px 18px;
    padding: 16px 12px;
    height: 440px;
    overflow-y: auto;
    border-left: 1px solid #d7d1c8;
    border-right: 1px solid #d7d1c8;
}

/* CHAT DATE */
.date-label {
    text-align: center;
    margin: 5px auto 18px;
}

.date-label span {
    background: #ffffff;
    color: #54656f !important;
    display: inline-block;
    padding: 6px 13px;
    border-radius: 7px;
    font-size: 11px;
}

/* MESSAGE ROW */
.message-row {
    display: flex;
    width: 100%;
    margin: 9px 0;
}

.message-row.mine {
    justify-content: flex-end;
}

.message-row.theirs {
    justify-content: flex-start;
}

/* MESSAGE BUBBLE */
.message {
    max-width: 76%;
    min-width: 95px;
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

/* SENDER */
.sender {
    color: #008069 !important;
    font-size: 12px;
    font-weight: 750;
    margin-bottom: 4px;
}

/* MESSAGE TEXT */
.message-text {
    color: #111b21 !important;
    font-size: 14px;
    line-height: 1.5;
    white-space: pre-wrap;
}

/* MESSAGE TIME */
.time {
    color: #667781 !important;
    font-size: 10px;
    text-align: right;
    margin-top: 4px;
}

/* EMPTY CHAT */
.empty-chat {
    text-align: center;
    margin: 100px auto;
}

.empty-chat span {
    background: #fff8d7;
    color: #54656f !important;
    font-size: 13px;
    padding: 9px 16px;
    border-radius: 8px;
}

/* CHAT INPUT */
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

/* MOBILE */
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

    .chat-area {
        height: 420px;
    }

    .message {
        max-width: 88%;
    }

    .brand-title {
        font-size: 34px;
    }
}

</style>
""", unsafe_allow_html=True)


# ---------------- LOGIN / SIGNUP ----------------
if st.session_state.user is None:

    st.markdown("""
    <div style="padding:20px 0;">
        <div class="brand-logo">💬</div>
        <div class="brand-title">TalkSpace</div>
        <div class="brand-subtitle">
            Connect. Chat. Share.
            <br>
            Your conversations, your community.
        </div>
    </div>
    """, unsafe_allow_html=True)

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

    st.markdown("""
    <div class="login-info">
        🔒 Secure Login · 💚 Stay Connected
        <br><br>
        © 2026 TalkSpace
    </div>
    """, unsafe_allow_html=True)


# ---------------- CHAT SCREEN ----------------
else:

    user = st.session_state.user

    # WHATSAPP NAVBAR
    st.markdown(f"""
    <div class="navbar">
        <div class="nav-left">
            <div class="nav-logo">💬</div>
            <div>
                <div class="nav-title">TalkSpace</div>
                <div class="nav-status">● Online · Public Group</div>
            </div>
        </div>
        <div class="nav-right">
            👤 {html.escape(user['name'])}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # LOGOUT
    col1, col2 = st.columns([3, 1])

    with col1:
        st.caption("Welcome to your conversation")

    with col2:
        if st.button("Logout", use_container_width=True):
            st.session_state.user = None
            st.rerun()

    # AUTO REFRESH
    st_autorefresh(
        interval=3000,
        key="talkspace_refresh"
    )

    # ---------------- LOAD MESSAGES ----------------
   
    # ---------------- LOAD MESSAGES ----------------
    try:

        messages = get_messages(user["token"])

        if messages:

            sorted_messages = sorted(
                messages.items(),
                key=lambda item: item[1].get("timestamp", 0)
            )

            for message_id, msg in sorted_messages:

                is_me = msg.get("uid") == user["uid"]

                sender = str(msg.get("name", "User"))
                message_text = str(msg.get("message", ""))
                timestamp = msg.get("timestamp", 0)

                try:
                    time_text = datetime.fromtimestamp(
                        timestamp / 1000
                    ).strftime("%I:%M %p")
                except (ValueError, TypeError, OSError):
                    time_text = ""

                # WhatsApp-style left and right messages
                with st.chat_message(
                    "user" if is_me else "assistant",
                    avatar="🟢" if is_me else "👤"
                ):

                    if not is_me:
                        st.markdown(f"**{sender}**")

                    st.markdown(message_text)

                    st.caption(time_text)

        else:

            st.markdown(
                """
                <div style="
                    text-align:center;
                    background:#fff8d7;
                    color:#54656f;
                    padding:10px;
                    border-radius:10px;
                    margin:30px auto;
                    max-width:300px;
                ">
                    🔒 Start your conversation!
                </div>
                """,
                unsafe_allow_html=True
            )

    except Exception as e:

        st.error(f"Could not load messages: {e}")


    # ---------------- SEND MESSAGE ----------------
    new_message = st.chat_input("Type a message...")

    if new_message and new_message.strip():

        try:
            send_message(
                user["token"],
                user["uid"],
                user["name"],
                new_message.strip()
            )

            st.rerun()

        except Exception as e:
            st.error(f"Message could not be sent: {e}")
