
import streamlit as st
import re

# PAGE CONFIGURATION
st.set_page_config(
    page_title="DeadlineGuard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CUSTOM DESIGN
st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    max-width: 1250px;
}

.hero {
    background: linear-gradient(120deg, #3730A3, #6366F1);
    padding: 32px;
    border-radius: 18px;
    color: white;
    margin-bottom: 24px;
}

.hero h1 {
    color: white;
    font-size: 36px;
    margin: 8px 0;
}

.hero p {
    color: #E0E7FF;
    font-size: 16px;
    margin-bottom: 0;
}

.hero-label {
    font-size: 12px;
    letter-spacing: 2px;
    color: #C7D2FE;
}

[data-testid="stMetric"] {
    background-color: white;
    border: 1px solid #E2E8F0;
    padding: 20px;
    border-radius: 14px;
    box-shadow: 0 3px 10px rgba(0,0,0,0.03);
}

[data-testid="stMetric"] * {
    color: #172554;
}

.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    min-height: 44px;
}

.stTextArea textarea {
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# SESSION STATE
if "history" not in st.session_state:
    st.session_state.history = []


# DEADLINE KEYWORDS
keywords = [
    "deadline", "due", "submit", "submission",
    "complete by", "no later than", "register by",
    "respond by", "last date", "closing date",
    "expires"
]


# DATE PATTERNS
date_patterns = [
    r"\b\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)(?:\s+\d{4})?\b",
    r"\b\d{1,2}/\d{1,2}/\d{4}\b",
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b(?:today|tomorrow)\b",
    r"\b(?:next\s+)?(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b"
]


# NORMALISE EMAIL FOR DUPLICATE DETECTION
def normalise_email(email):
    return " ".join(email.lower().split())


# DUPLICATE DETECTION
def is_duplicate(email):

    return any(
        normalise_email(item["email"]) == normalise_email(email)
        for item in st.session_state.history
    )


# EMAIL ANALYSIS FUNCTION
def analyse_email(email):

    matched_keywords = []
    detected_dates = []

    for word in keywords:
        if word in email.lower():
            matched_keywords.append(word)

    for pattern in date_patterns:
        matches = re.findall(
            pattern, email, re.IGNORECASE
        )
        detected_dates.extend(matches)

    detected_dates = list(dict.fromkeys(detected_dates))

    return matched_keywords, detected_dates


# SIDEBAR NAVIGATION
with st.sidebar:

    st.title("🛡️ DeadlineGuard")
    st.caption("YOUR AI DEADLINE ASSISTANT")

    st.divider()

    st.caption("WORKSPACE")

    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Analyse Email",
            "Calendar",
            "Email Accounts",
            "Settings"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.caption("Student Workspace")
    st.caption("DeadlineGuard · Version 0.3")


# DASHBOARD
if page == "Dashboard":

    st.markdown("""
    <div class="hero">
        <div class="hero-label">
            SMART DEADLINE MANAGEMENT
        </div>
        <h1>Your deadlines, under control.</h1>
        <p>
            Turn scattered academic emails into clear,
            actionable tasks. Stay organised. Stay ahead.
        </p>
    </div>
    """, unsafe_allow_html=True)

    total_emails = len(st.session_state.history)

    total_dates = sum(
        len(item["dates"])
        for item in st.session_state.history
    )

    potential_deadlines = sum(
        1 for item in st.session_state.history
        if item["keywords"]
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Emails analysed", total_emails)
    col2.metric("Dates detected", total_dates)
    col3.metric(
        "Emails with potential deadlines",
        potential_deadlines
    )

    st.divider()

    st.subheader("Recent activity")

    if not st.session_state.history:
        st.info(
            "No emails analysed yet. "
            "Open Analyse Email to get started."
        )

    else:
        for item in reversed(st.session_state.history):

            with st.container(border=True):

                if item["keywords"]:
                    st.success("Potential deadline detected")
                else:
                    st.info("No deadline detected")

                if item["dates"]:
                    st.write(
                        "📅 Possible dates:",
                        ", ".join(item["dates"])
                    )

                with st.expander("View original email"):
                    st.text(item["email"])


# EMAIL ANALYSIS PAGE
elif page == "Analyse Email":

    st.markdown("""
    <div class="hero">
        <div class="hero-label">
            EMAIL INTELLIGENCE
        </div>
        <h1>Analyse an email</h1>
        <p>
            Identify important dates and potential deadlines
            hidden in your inbox.
        </p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([2, 1])

    with col1:

        with st.container(border=True):

            st.subheader("Email content")

            email = st.text_area(
                "Paste your email below",
                placeholder="Dear students...",
                height=250
            )

            analyse = st.button(
                "Analyse Email",
                type="primary",
                use_container_width=True
            )

    with col2:

        with st.container(border=True):

            st.subheader("How it works")

            st.write("1. Paste an academic email.")
            st.write("2. Check for duplicate emails.")
            st.write("3. Detect deadline-related keywords.")
            st.write("4. Extract possible deadline dates.")
            st.write("5. Review the results.")

            st.caption(
                "AI-powered analysis is coming soon."
            )

    if analyse:

        clean_email = email.strip()

        if not clean_email:
            st.warning("Please enter an email.")

        elif is_duplicate(clean_email):

            st.warning(
                "This email has already been analysed. "
                "No duplicate record was created."
            )

            st.info(
                "You can view the previous results "
                "on your Dashboard."
            )

        else:

            matched_keywords, detected_dates = analyse_email(
                clean_email
            )

            result = {
                "email": clean_email,
                "keywords": matched_keywords,
                "dates": detected_dates
            }

            st.session_state.history.append(result)

            st.divider()
            st.subheader("Analysis results")

            if matched_keywords:

                st.success("Potential deadline detected!")

                st.write(
                    "Matched keywords:",
                    ", ".join(matched_keywords)
                )

                if detected_dates:

                    st.subheader("Possible deadline dates")

                    for date in detected_dates:

                        with st.container(border=True):
                            st.write("📅", date)

                else:
                    st.warning("No specific date found.")

            else:
                st.info("No deadline detected.")

            with st.expander("View original email"):
                st.text(clean_email)


# CALENDAR PAGE
elif page == "Calendar":

    st.title("📅 Deadline Calendar")

    st.info(
        "Calendar integration is coming soon. "
        "Detected dates will appear here once we implement "
        "structured AI extraction."
    )


# EMAIL ACCOUNTS PAGE
elif page == "Email Accounts":

    st.title("📨 Connected Email Accounts")

    st.write(
        "Connect your inbox to automatically "
        "identify important deadlines."
    )

    with st.container(border=True):
        st.subheader("Agentboxd")
        st.caption("Planned automatic email ingestion")
        st.button("Connect Agentboxd", disabled=True)

    with st.container(border=True):
        st.subheader("Gmail")
        st.caption("Coming soon")
        st.button("Connect Gmail", disabled=True)

    with st.container(border=True):
        st.subheader("Microsoft Outlook")
        st.caption("Coming soon")
        st.button("Connect Outlook", disabled=True)


# SETTINGS PAGE
elif page == "Settings":

    st.title("⚙️ Settings")

    st.subheader("Analysis history")

    st.write(
        "Clear all email analysis results "
        "from your current session."
    )

    if st.button("Clear history"):
        st.session_state.history = []
        st.success("History cleared successfully.")





    
