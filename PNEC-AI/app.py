"""PNEC AI. Start with python -m streamlit run app.py."""

import os
from urllib.parse import urlsplit

import streamlit as st

from chatbot import MAX_CHARS, get_assistant
from pnec.fields import explain_lines
from pnec.nlp import clean_text
from pnec.style import BRAND, CSS, WELCOME

st.set_page_config(page_title="PNEC AI · Student assistant", page_icon="🎓", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
state = st.session_state
for key, value in dict(
    page="Ask PNEC", messages=[], pending="", report=None, upload_id=0, local=False
).items():
    state.setdefault(key, value)


def clear_form():
    state.report = None
    state.pop("transcript", None)
    state.upload_id += 1


def navigate(name):
    if state.page == "Form reader" and name != state.page:
        clear_form()
    state.page = name


def ask_next(text):
    navigate("Ask PNEC")
    state.pending = text


def clear_chat():
    state.messages = []
    state.pending = ""
    navigate("Ask PNEC")


def source_link(row, shown=None):
    shown = set() if shown is None else shown
    if not row.links:
        st.caption("Local CSV entry · No reference link supplied")
    for i, url in enumerate(row.links, 1):
        if url in shown:
            continue
        shown.add(url)
        title = urlsplit(url).hostname
        if "Joining-Instructions-Booklet-2024-" in url:
            title = "PNEC joining guide (2024)"
        if len(row.links) > 1:
            title = f"{i}. {title}"
        date = f" · Checked {row.reviewed}" if row.reviewed else ""
        st.caption(f"[{title} ↗]({url}){date}")
    if row.source_note:
        st.caption(f"Record {row.id} · {row.source_note}")


try:
    bot = get_assistant()
except (OSError, ValueError) as error:
    st.error(f"Could not load the knowledge base. {error}")
    st.stop()

with st.sidebar:
    st.markdown(BRAND, unsafe_allow_html=True)
    for label, icon in [
        ("Ask PNEC", "forum"),
        ("Form reader", "document_scanner"),
        ("Browse answers", "menu_book"),
    ]:
        st.button(
            label,
            icon=f":material/{icon}:",
            key="nav_" + icon,
            width="stretch",
            type="primary" if label == state.page else "secondary",
            on_click=navigate,
            args=(label,),
        )
    st.divider()
    st.markdown('<div class="eyebrow">Conversation</div>', unsafe_allow_html=True)
    st.button("New chat", icon=":material/add:", width="stretch", on_click=clear_chat)
    if state.messages:
        history_text = "\n\n".join(
            ("You" if m["role"] == "user" else "PNEC AI")
            + "\n"
            + m["content"]
            + (
                (
                    "\n"
                    + "\n".join(
                        dict.fromkeys(url for row in m["reply"].sources for url in row.links)
                    )
                )
                if "reply" in m
                else ""
            )
            for m in state.messages
        )
        st.download_button(
            "Save transcript",
            history_text,
            "PNEC-chat.txt",
            mime="text/plain",
            icon=":material/download:",
            width="stretch",
        )
    st.divider()
    st.markdown('<div class="eyebrow">Search settings</div>', unsafe_allow_html=True)
    st.toggle(
        "Show ranking",
        key="details",
        help="View word stems, spelling corrections and ranked sources.",
    )
    st.toggle(
        "Use local Ollama",
        key="local",
        help="Optional. Requires a local Ollama installation with a model already downloaded.",
    )
    if state.local:
        st.text_input(
            "Local model tag", value=os.getenv("PNEC_OLLAMA_MODEL", "qwen3:1.7b"), key="model"
        )
        st.caption(
            "Sends each matched question and answer to Ollama on this computer. Keep cloud features disabled. Check rewrites against the source."
        )
    st.divider()
    st.markdown(
        '<div class="status"><span class="dot"></span>Local search ready</div>',
        unsafe_allow_html=True,
    )
    st.caption(f"{len(bot.records)} answers · {len(bot.index.topics)} topics")
    st.caption(
        "MiniLM + BM25 + reranking" if bot.index.models else "BM25 + word and character TF-IDF"
    )
    st.caption("Student project · Unofficial guide")

if bot.index.warning:
    st.info(bot.index.warning)


def details(reply):
    if not state.details or not reply.rankings:
        return
    with st.expander("How this matched", expanded=True):
        for rank in reply.rankings:
            st.text("Search query  " + rank.query)
            if rank.changes:
                st.caption("Spelling  " + " · ".join(f"{a} → {b}" for a, b in rank.changes))
            st.caption(f"Predicted category  {rank.category}   ·   {rank.mode} mode")
            st.code("   ".join(rank.tokens) or "(no matching terms)", language=None)
            st.dataframe(
                [
                    {
                        "Question": hit.record.question,
                        "Lexical": round(hit.lexical, 3),
                        "Semantic": round(hit.semantic, 3),
                        "Reranker": round(hit.cross, 3),
                        "Final": round(hit.score, 3),
                    }
                    for hit in rank.hits[:3]
                ],
                hide_index=True,
                width="stretch",
            )
        st.caption(
            "These scores rank candidates. They are not probabilities of correctness. An exact question or alias gets first priority."
        )


def render_reply(reply):
    st.write(reply.text)
    if reply.notice:
        st.caption(reply.notice)
    if reply.generated:
        with st.expander("Local rewrite · View original wording"):
            for row in reply.sources:
                st.write(row.answer)
    shown = set()
    for row in reply.sources:
        source_link(row, shown)
    details(reply)


def chat():
    if state.pending:
        question = state.pending
        state.pending = ""
        model = state.get("model", "").strip() if state.local else None
        with st.spinner("Checking campus sources…"):
            reply = bot.ask(question, state.messages, model)
        state.messages.extend(
            [{"role": "user", "content": question}, {**reply.history_entry(), "reply": reply}]
        )
        state.messages = state.messages[-20:]
    if not state.messages:
        st.markdown(WELCOME, unsafe_allow_html=True)
        st.subheader("Try a question")
        samples = [
            ("How do I apply for admission?", "school"),
            ("What are the library hours?", "schedule"),
            ("Can I study Computer Science?", "terminal"),
            ("How can I get a hostel room?", "apartment"),
            ("What does a semester cost?", "payments"),
            ("Which bus routes are available?", "directions_bus"),
        ]
        for i, col in enumerate(st.columns(2)):
            with col:
                for text, icon in samples[i::2]:
                    st.button(
                        text,
                        key="ask_" + icon,
                        width="stretch",
                        icon=f":material/{icon}:",
                        on_click=ask_next,
                        args=(text,),
                    )
        st.caption("Try “Library kab khulti hai?” and follow up with “What’s its number?”")
    else:
        st.markdown(
            '<div class="eyebrow">PNEC AI &nbsp; / &nbsp; Conversation</div>',
            unsafe_allow_html=True,
        )
        for entry in state.messages:
            with st.chat_message(entry["role"]):
                if entry["role"] == "user":
                    st.text(entry["content"])
                else:
                    render_reply(entry["reply"])
        last = state.messages[-1]["reply"]
        if last.suggestions:
            st.caption("Related questions" if last.sources else "Choose a question")
            for i, suggestion in enumerate(last.suggestions):
                st.button(
                    suggestion,
                    key=f"related_{i}",
                    icon=":material/arrow_forward:",
                    on_click=ask_next,
                    args=(suggestion,),
                )
        st.caption(
            "Keeps the last 10 exchanges in this session. Check dates and charges with the office."
        )
    if prompt := st.chat_input("Ask about PNEC…", max_chars=MAX_CHARS):
        state.pending = prompt
        st.rerun()


def browse():
    st.markdown('<div class="eyebrow">Knowledge base</div>', unsafe_allow_html=True)
    st.title("Browse answers")
    st.write("Explore the records used in chat. Open a question to read its source.")
    left, right = st.columns([2, 1])
    text = left.text_input("Search", placeholder="Search questions and answers")
    cat = right.selectbox(
        "Category", ["All categories"] + sorted({r.category for r in bot.records})
    )
    matches = [
        r
        for r in bot.records
        if (cat == "All categories" or cat == r.category)
        and clean_text(text) in clean_text(" ".join((*r.variants, r.answer, r.topic)))
    ]
    st.caption(f"{len(matches)} results")
    page_size = 25
    offset = 0
    if len(matches) > page_size:
        pages = (len(matches) + page_size - 1) // page_size
        page = st.selectbox(
            "Page",
            range(1, pages + 1),
            format_func=lambda number: f"{number} of {pages}",
            key=f"page_{cat}_{clean_text(text)}",
        )
        offset = (page - 1) * page_size
    for r in matches[offset : offset + page_size]:
        with st.expander(r.question):
            if r.caution:
                st.warning(r.caution)
            st.write(r.answer)
            source_link(r)
            st.button("Ask in chat", key="browse_" + r.id, on_click=ask_next, args=(r.question,))


def reset_scan():
    state.report = None
    state.pop("transcript", None)


def forms():
    st.markdown('<div class="eyebrow">Local document OCR</div>', unsafe_allow_html=True)
    st.title("Understand a form")
    st.write(
        "Read a printed form and check what the fields mean. Cover personal details before uploading."
    )
    st.caption("JPEG, PNG or WebP · Up to 10 MB and 24 MP · Best with printed English labels")
    page = st.file_uploader(
        "Choose a page",
        type=["png", "jpg", "jpeg", "webp"],
        key=f"file_{state.upload_id}",
        on_change=reset_scan,
    )
    if page is not None:
        angle = st.selectbox(
            "Rotate clockwise before reading",
            [0, 90, 180, 270],
            format_func=lambda n: f"{n}°",
            on_change=reset_scan,
        )
        a, b = st.columns(2)
        if a.button(
            "Read this form", type="primary", icon=":material/document_scanner:", width="stretch"
        ):
            reset_scan()
            try:
                from pnec.documents import analyze_document

                with st.spinner("Reading the page locally…"):
                    state.report = analyze_document(page.getvalue(), page.type, angle)
            except (ValueError, RuntimeError) as error:
                st.error(str(error))
            except (ImportError, OSError):
                st.error("Install the full requirements.txt to enable local OCR.")
            except Exception:
                st.error(
                    "The reader could not process this page. Try a clear photo of one flat page."
                )
        b.button("Clear page and results", on_click=clear_form, width="stretch")
    if state.report and page is not None:
        report = state.report
        st.subheader("Field guide")
        st.caption(
            f"{len(report.lines)} text regions · {len(report.fields)} labels recognised · Skew correction {report.angle:g}°"
        )
        for note in report.notes:
            st.warning(note)
        if not report.fields:
            st.info(
                "No familiar fields were clear. Retry with a closer photo or correct the text below."
            )
        for field in report.fields:
            flag = " · Check this label" if field.uncertain else ""
            st.markdown(f"**{field.label}**{flag}  \n{field.explanation}")
        if report.lines:
            with st.expander("Review extracted text · May contain personal information"):
                weak = [str(i) for i, (_, score) in enumerate(report.lines, 1) if score < 0.80]
                if weak:
                    st.caption("Check lines " + ", ".join(weak))
                original = "\n".join(s for s, _ in report.lines)
                edited = st.text_area(
                    "Correct a label, one per line", original, height=220, key="transcript"
                )
                if edited != original:
                    corrected = explain_lines([(text, 1.0) for text in edited.splitlines()])
                    st.caption("Guide for edited labels")
                    for item in corrected:
                        st.write(f"{item.label} — {item.explanation}")
                    if not corrected:
                        st.caption("No known labels found.")
                st.download_button(
                    "Save extracted text", edited, "PNEC-form-text.txt", "text/plain"
                )
    st.divider()
    st.caption(
        "The reader runs on the computer hosting this app. It does not send forms to Ollama or a cloud model. It can miss text, handwriting and checkbox states. Confirm unclear instructions with the office."
    )


if state.page == "Ask PNEC":
    chat()
elif state.page == "Browse answers":
    browse()
else:
    forms()
