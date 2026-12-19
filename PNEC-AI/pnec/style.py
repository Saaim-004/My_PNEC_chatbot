"""Static Streamlit UI styles. No remote assets or dynamic HTML from chat."""

CSS = """
<style>
[data-testid="stHeader"] {background:transparent;height:3rem;}
#MainMenu, .stDeployButton, [data-testid="stAppDeployButton"], [data-testid="stDeployButton"], footer {display:none!important;}
[data-testid="stSidebarCollapsedControl"] {visibility:visible!important; background:#fbfcfd; border-radius:10px;}
[data-testid="stSidebar"] [data-baseweb="checkbox"]>div:first-child {border:1px solid #76979d;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {color:#b6d2d7!important;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.78rem;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:0;}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]>div {padding:0;}
.stMain button[kind="primary"] [data-testid="stIconMaterial"] {color:white!important;}
.block-container {max-width: 1000px; padding:3.2rem 3.25rem 6rem;}
[data-testid="stSidebar"] {background:#102f40;min-width:260px;max-width:284px;border-right:0;}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding:.8rem .9rem 1rem;}
[data-testid="stSidebar"] :is(p,h1,h2,h3,span,small,label) {color:#e7f2f4;}
[data-testid="stSidebar"] :is(small,[data-testid="stCaptionContainer"] p){color:#bbd1d8;font-size:.83rem;line-height:1.5;}
[data-testid="stSidebar"] hr {border-color:#446270;margin:.7em 0;}
[data-testid="stSidebar"] button[kind="secondary"] {border:1px solid transparent; background:transparent;justify-content:flex-start;padding:.64rem .92rem;border-radius:10px;}
[data-testid="stSidebar"] button[kind="secondary"]:hover {background:#224858;border-color:#52717e;}
[data-testid="stSidebar"] button[kind="primary"] {border:1px solid #27605e;background:#205855;justify-content:flex-start;padding:.64rem .92rem;border-radius:10px;}
[data-testid="stSidebar"] button p {font-weight:500;}
[data-testid="stSidebar"] [data-testid="stTextInput"] input {color:#153343;}
.brand {display:flex;align-items:center;gap:.9em;padding:.2em 0 1.75rem;}
.brand b {display:block;font-size:1.34rem;font-weight:700;color:#fff;letter-spacing:-.035em;}
.brand small {font-size:.74rem!important;color:#b2cdd3!important;}
.eyebrow {font-size:.69rem;font-weight:700;letter-spacing:.15em;color:#167265;text-transform:uppercase;padding-bottom:7px;}
[data-testid="stSidebar"] .eyebrow{color:#90c9c2;margin-top:.4rem;padding:0;}
.welcome {border-radius:20px;background:linear-gradient(110deg,#112f40,#154854);padding:2.1rem 2.3rem;position:relative;overflow:hidden;margin:4px 0 12px;}
.welcome .eyebrow {color:#9cded1;position:relative;z-index:1;}
.welcome h1 {color:white;letter-spacing:-.043em;font-weight:650;font-size:2.3rem;max-width:70%;line-height:1.1;padding:.5rem 0 .87rem;position:relative;z-index:1;}
.welcome p {color:#d9eaed;line-height:1.55;font-size:1rem;max-width:66%;margin:0;position:relative;z-index:1;}
.welcome svg {position:absolute;right:-.5%;bottom:0;width:33%;height:auto;}
h1,h2,h3 {letter-spacing:-.03em;}
h1 {font-size:2rem;}
h2 {font-size:1.34rem;padding-top:.55rem;}
h3 {font-size:1.1rem;}
[data-testid="stMain"] [data-testid="stButton"] button[kind="secondary"] {text-align:left;justify-content:flex-start;min-height:3.5rem;background:white;border:1px solid #d8e3e7;border-radius:12px;padding:.8em 1em;transition:background .15s;}
[data-testid="stMain"] [data-testid="stButton"] button[kind="secondary"]:hover {background:#eaf6f2;border-color:#76ab9d;color:#125a51;}
:is(.stButton, .stDownloadButton) button span[data-testid="stIconMaterial"] {color:#178277;}
[data-testid="stSidebar"] .stButton button span[data-testid="stIconMaterial"] {color:#90d7c5;}
[data-testid="stChatMessage"] {padding:1.05rem 1.2rem;border-radius:15px;background:white;border:1px solid #dfebee;gap:1rem;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {background:#edf5f4;border-color:#dbeae6;}
[data-testid="stChatMessageAvatarUser"] {background:#b5dad1;color:#154b45;}
[data-testid="stChatMessageAvatarAssistant"] {background:#143f50;color:#fff;}
[data-testid="stChatMessage"] p {line-height:1.62;}
[data-testid="stBottom"] .block-container {padding-top:0;padding-bottom:1.6rem;}
[data-testid="stChatInput"] {border-radius:16px;border:1px solid #afccc6;background:white;box-shadow:0 4px 20px #1749520d;}
[data-testid="stChatInput"] textarea {background:transparent;font-size:1rem;}
[data-testid="stChatInput"] button {color:#056b60;}
[data-testid="stExpander"] details {border:1px solid #dce7e9; background:white; border-radius:12px;}
.status {display:flex;gap:.55rem;align-items:center;font-size:.86rem;color:#d6f0e9;font-weight:600;}
.dot {display:inline-block;width:.53rem;height:.53rem;background:#7ce3b6;border-radius:50%;}
@media(max-width:760px){
.block-container {padding:3rem 1rem 5rem;}
.welcome {padding:1.45rem;}
.welcome h1 {font-size:1.82rem; max-width:100%;}
.welcome p {font-size:.92rem;max-width:95%;}
.welcome svg {opacity:.13;width:60%;}
[data-testid="stChatMessage"] {padding:.8rem;gap:.5rem;}
}
</style>
"""
BRAND = """
<div class="brand"><svg width="44" height="44" viewBox="0 0 44 44" fill="none">
<rect width="44" height="44" rx="12" fill="#abe6d6"/>
<path d="M8 14l14-6 14 6-14 6zM12 19v9l10 5 10-5v-9M22 22v11M36 15v10" stroke="#0e4550" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round"/>
</svg><div><b>PNEC AI</b><small>Student assistant</small></div></div>"""
WELCOME = """
<section class="welcome">
<div class="eyebrow">NUST &nbsp; / &nbsp; PNEC Karachi</div>
<h1>What can I help you find?</h1>
<p>Ask about admissions, courses or campus life. Try English or Roman Urdu, then follow the source link to check the details.</p>
<svg viewBox="0 0 300 220" fill="none" stroke="#96d8ce" stroke-width="1.5" stroke-linejoin="round">
<circle cx="203" cy="99" r="78" fill="#1b565f" stroke="none"/>
<circle cx="203" cy="99" r="91" stroke-opacity=".23"/>
<path d="M14 206h282M21 194h266M36 180h242M55 107l104-49 105 49zM60 114h198v10H60zM44 180v-9h230v9M159 57V22m0 2c16 0 20 10 40 6v17c-20 4-24-6-40-6"/>
<path d="M72 124v47m14-47v47m25-47v47m14-47v47m26-47v47m14-47v47m25-47v47m14-47v47m25-47v47m14-47v47"/>
<path d="M83 100l76-35 77 35z" opacity=".6"/><circle cx="159" cy="87" r="7"/>
<path d="M6 95h35m-23-8h38m189-25h35M42 44l8 5 9-7m11-7 6 4 8-6" opacity=".6"/>
</svg></section>
"""
