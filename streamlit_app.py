"""Run from the repository root with streamlit run streamlit_app.py."""
import pandas as pd
import streamlit as st

from core.appointments import DEPARTMENTS, available_slots, book_appointment, list_appointments
from core.classifier import classify_intent
from core.llm_client import is_live
from core.rag import VerticalKnowledgeBase
from core.tickets import create_ticket, list_tickets, update_status
from presentation import banner, theme

st.set_page_config(page_title="Rasai AI · Help desk", page_icon="💬", layout="wide")
theme()
state = st.session_state


@st.cache_resource
def knowledge(service):
    return VerticalKnowledgeBase(f"data/{service}_docs")


def navigate(view):
    state.view = view


state.setdefault("view", "Ask Rasai")
state.setdefault("my_tickets", [])
state.setdefault("my_bookings", [])
brand, choice = st.columns([2, 1], vertical_alignment="center")
brand.markdown('<div class="brand"><b>R</b>Rasai AI<span>Service portal</span></div>',
               unsafe_allow_html=True)
vertical = choice.selectbox("Service", ["University / HEC", "Hospital"],
                            label_visibility="collapsed", on_change=navigate, args=("Ask Rasai",))
hospital = vertical == "Hospital"
service = "hospital" if hospital else "university"
history = state.setdefault(f"history_{service}", [])
draft = f"draft_{service}"
banner(hospital)

pages = [("Ask Rasai", "forum"), ("My tickets", "confirmation_number")]
if hospital:
    pages.append(("Appointments", "calendar_month"))
for col, (name, icon) in zip(st.columns(len(pages)), pages):
    col.button(name, type="primary" if state.view == name else "secondary",
               icon=f":material/{icon}:", use_container_width=True, on_click=navigate, args=(name,))

st.caption("Demo only · Use fictional information. No real requests or bookings are sent. "
           + ("A configured AI provider may process messages." if is_live() else "Local policy search"))
if notice := state.pop("notice", None):
    st.success(notice)


def respond(question, force_search=False):
    result = {"intent": "query"} if force_search else classify_intent(question)
    intent = result["intent"]
    if intent == "complaint":
        state[draft] = (question, result["priority"])
        return {"answer": "Review your complaint below before creating a demo ticket."}
    if intent == "appointment":
        if hospital:
            return {"answer": "Choose a department and a sample time in Appointments.", "booking": True}
        return {"answer": "Sample appointments are available only in the Hospital service. Switch services above."}
    return knowledge(service).answer(question)


def show_conversation():
    for message, response in history:
        with st.chat_message("user"):
            st.text(message)
        with st.chat_message("assistant"):
            if response.get("mode"):
                st.caption(response["mode"])
            st.write(response["answer"])
            if response.get("retrieved_chunks"):
                with st.expander("View source passages"):
                    for match in response["retrieved_chunks"]:
                        st.caption(match["source"])
                        st.text(match["text"])
    if history and history[-1][1].get("booking"):
        st.button("Choose a time", on_click=navigate, args=("Appointments",))


def chat():
    examples = (["What are the OPD timings?", "When are lab reports ready?", "How do billing disputes work?"]
                if hospital else ["How long do transcripts take?", "How is my scholarship verified?",
                                  "How do I request a fee refund?"])
    selected = None
    if not history:
        st.subheader("Popular questions")
        for col, question in zip(st.columns(3), examples):
            if col.button(question, use_container_width=True):
                selected = question
    show_conversation()
    if draft in state:
        message, priority = state[draft]
        with st.form(f"review_{service}"):
            edited = st.text_area("Complaint summary", message, max_chars=800)
            st.caption(f"{vertical} · {priority.title()} priority · Stored in the demo database")
            submit, cancel = st.columns(2)
            if submit.form_submit_button("Create ticket", type="primary", use_container_width=True):
                if edited.strip():
                    ticket = create_ticket(edited.strip(), priority, service)
                    state.my_tickets.append(ticket["id"])
                    history[-1] = (edited.strip(), {"answer": f"Ticket #{ticket['id']} created. Track it in My tickets."})
                    del state[draft]
                    st.rerun()
                else:
                    st.warning("Enter a short summary.")
            if cancel.form_submit_button("Discard draft", use_container_width=True):
                del state[draft]
                history.pop()
                st.rerun()
        return
    with st.container(border=True):
        st.subheader("Ask a question or report an issue")
        mode = st.radio("Request type", ["Auto detect", "Search policies", "File complaint"],
                        horizontal=True, label_visibility="collapsed", key=f"mode_{service}")
        with st.form(f"question_{service}", clear_on_submit=True):
            query = st.text_input("Your message", placeholder="Describe what you need help with…",
                                  max_chars=800, label_visibility="collapsed")
            send = st.form_submit_button("Continue", type="primary", use_container_width=True)
    if selected or send:
        question = selected or query.strip()
        if not question:
            st.warning("Type a message first.")
            return
        with st.spinner("Checking your request…"):
            if mode == "File complaint" and not selected:
                state[draft] = (question, "medium")
                response = {"answer": "Review your complaint below before creating a demo ticket."}
            else:
                response = respond(question, bool(selected) or mode == "Search policies")
        history.append((question, response))
        del history[:-20]
        st.rerun()
    if history and st.button("Clear conversation"):
        history.clear()
        st.rerun()


def tickets():
    st.subheader("My tickets")
    rows = [r for r in list_tickets(service) if r[0] in state.my_tickets]
    if not rows:
        st.info("No tickets for this service in this session. Choose File complaint in Ask Rasai to start.")
        return
    headings = ["ID", "Service", "Category", "Department", "Summary", "Priority", "Status",
                "Target", "Timeline", "Created"]
    frame = pd.DataFrame(rows, columns=headings)
    left, right = st.columns([2, 1])
    term = left.text_input("Search tickets", placeholder="Number, department or summary").strip()
    status = right.selectbox("Status", ["All", "Pending", "Resolved"])
    if status != "All":
        frame = frame[frame.Status == status.lower()]
    if term and not frame.empty:
        frame = frame[frame[["ID", "Department", "Summary"]].astype(str).agg(" ".join, axis=1)
                      .str.contains(term, case=False, regex=False)]
    if frame.empty:
        st.info("No matching tickets. Try a different filter.")
        return
    st.dataframe(frame.drop(columns="Service"), hide_index=True, use_container_width=True)
    pending = frame[frame.Status == "pending"]
    if not pending.empty:
        options = {r.ID: f"#{r.ID} · {r.Summary}" for r in pending.itertuples()}
        chosen = st.selectbox("Select a ticket to resolve", list(options), format_func=options.get)
        if st.button("Mark resolved", type="primary"):
            update_status(chosen, "resolved")
            state.notice = f"Ticket #{chosen} resolved."
            st.rerun()


def appointments():
    st.subheader("Sample appointments")
    dept = st.selectbox("Department", DEPARTMENTS)
    slots = available_slots(dept)
    if slots:
        with st.container(border=True):
            alias = st.text_input("Fictional alias", max_chars=50, placeholder="Demo visitor")
            # Bind the actual slot value to a button so stale pages cannot silently book another time.
            st.caption("Select a time to confirm a sample booking. Times are illustrative.")
            for i, col in enumerate(st.columns(3)):
                for slot in slots[i::3]:
                    if col.button(slot, key=f"book_{dept}_{slot}", use_container_width=True):
                        result = book_appointment(alias, dept, slot)
                        if result["success"]:
                            state.my_bookings.append(result["id"])
                            state.notice = result["message"]
                            st.rerun()
                        else:
                            st.error(result["message"])
    else:
        st.info("No sample times remain for this department.")
    rows = [r for r in list_appointments() if r[0] in state.my_bookings]
    if rows:
        st.subheader("My bookings")
        st.dataframe(pd.DataFrame(rows, columns=["ID", "Alias", "Department", "Time", "Status", "Created"]),
                     hide_index=True, use_container_width=True)


if state.view == "Ask Rasai":
    chat()
elif state.view == "My tickets":
    tickets()
elif hospital:
    appointments()
st.caption("Only records created in this browser session are shown. Reloading may reset your view.")
