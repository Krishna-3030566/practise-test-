# frontend_fin.py

import streamlit as st
from backend import Backend
from psycopg2 import OperationalError
from datetime import date, time

# --- Database Connection Details ---
# Updated database name to 'db1'
DB_NAME = 'db1'
DB_USER = 'postgres'
DB_PASSWORD = 'Kannan@123'
DB_HOST = 'localhost'

# --- Frontend Logic ---
st.set_page_config(layout="wide")
st.title("Event Management System")

# Initialize the backend and handle connection errors
try:
    db = Backend(dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST)
    user_id = db.get_user_id()
    if 'db_error' in st.session_state:
        del st.session_state['db_error']
except OperationalError as e:
    st.session_state['db_error'] = f"Failed to connect to the database. Please check your connection details and ensure the database exists. Error: {e}"

if 'db_error' in st.session_state:
    st.error(st.session_state['db_error'])
    st.stop()

# --- Page Navigation ---
page = st.sidebar.radio("Navigation", ["Dashboard", "Manage Events", "Event Insights"])

# --- Dashboard ---
if page == "Dashboard":
    st.header("Upcoming Events")
    events = db.get_all_events()
    for event in events:
        event_id, _, event_name, event_date, event_time, location, description = event
        st.subheader(f"**{event_name}**")
        st.write(f"**Date:** {event_date.strftime('%Y-%m-%d')} at {event_time.strftime('%H:%M')}")
        st.write(f"**Location:** {location}")
        st.write(f"**Description:** {description}")
        if st.button(f"View/Register for '{event_name}'", key=f"view_{event_id}"):
            st.session_state.update(page="Manage Events", selected_event=event_id, mode="register")
            st.experimental_rerun()
        st.markdown("---")

# --- Manage Events ---
elif page == "Manage Events":
    st.header("Manage Events and Tickets")
    
    if "selected_event" not in st.session_state:
        st.session_state.selected_event = None
    if "mode" not in st.session_state:
        st.session_state.mode = "list"

    if st.session_state.selected_event and st.session_state.mode == "register":
        event_id = st.session_state.selected_event
        event = db.get_event_by_id(event_id)
        if event:
            _, _, event_name, event_date, event_time, location, description = event
            st.subheader(f"Register for: {event_name}")
            st.write(f"**Date:** {event_date.strftime('%Y-%m-%d')} | **Time:** {event_time.strftime('%H:%M')}")
            st.write(f"**Location:** {location}")
            
            with st.form("register_form"):
                st.write("Attendee Information")
                attendee_name = st.text_input("Full Name")
                attendee_email = st.text_input("Email")
                
                st.write("Ticket Selection")
                tickets = db.get_tickets_by_event(event_id)
                ticket_options = {t[2]: t for t in tickets}
                selected_ticket_type = st.selectbox("Select Ticket Type", list(ticket_options.keys()))
                
                if st.form_submit_button("Complete Registration"):
                    selected_ticket = ticket_options[selected_ticket_type]
                    ticket_id, _, _, price, quantity_available, quantity_sold = selected_ticket
                    if quantity_available > quantity_sold:
                        db.register_attendee(event_id, ticket_id, attendee_name, attendee_email)
                        st.success(f"Registration successful for {attendee_name}!")
                    else:
                        st.error("Sorry, this ticket type is sold out.")
            
        if st.button("Back to Event List"):
            st.session_state.selected_event = None
            st.session_state.mode = "list"
            st.experimental_rerun()
            
    elif st.session_state.selected_event:
        event_id = st.session_state.selected_event
        event = db.get_event_by_id(event_id)
        if event:
            _, _, event_name, event_date, event_time, location, description = event
            
            st.subheader(f"Editing Event: {event_name}")
            with st.form("edit_event_form"):
                new_name = st.text_input("Event Name", event_name)
                new_date = st.date_input("Date", event_date)
                new_time = st.time_input("Time", event_time)
                new_location = st.text_input("Location", location)
                new_description = st.text_area("Description", description)
                col1, col2 = st.columns(2)
                with col1:
                    if st.form_submit_button("Update Event"):
                        db.update_event(event_id, new_name, new_date, new_time, new_location, new_description)
                        st.success("Event updated successfully!")
                with col2:
                    if st.form_submit_button("Delete Event"):
                        db.delete_event(event_id)
                        st.success("Event deleted successfully!")
                        st.session_state.selected_event = None
                        st.experimental_rerun()
            
            st.markdown("---")
            st.subheader("Manage Tickets")
            tickets = db.get_tickets_by_event(event_id)
            for ticket in tickets:
                ticket_id, _, ticket_type, price, quantity_available, quantity_sold = ticket
                st.write(f"**Type:** {ticket_type} | **Price:** ${price} | **Available:** {quantity_available} | **Sold:** {quantity_sold}")
                
            with st.form("add_ticket_form"):
                st.write("Add New Ticket Type")
                new_ticket_type = st.text_input("Ticket Type")
                new_price = st.number_input("Price", min_value=0.01)
                new_quantity = st.number_input("Quantity Available", min_value=1, step=1)
                if st.form_submit_button("Add Ticket"):
                    db.create_ticket(event_id, new_ticket_type, new_price, new_quantity)
                    st.success("Ticket added successfully!")
                    st.experimental_rerun()
        
        if st.button("Back to Event List"):
            st.session_state.selected_event = None
            st.experimental_rerun()
    else:
        st.subheader("Create a New Event")
        with st.form("create_event_form"):
            name = st.text_input("Event Name")
            event_date = st.date_input("Date")
            event_time = st.time_input("Time")
            location = st.text_input("Location")
            description = st.text_area("Description")
            if st.form_submit_button("Create Event"):
                event_id = db.create_event(user_id, name, event_date, event_time, location, description)
                st.success(f"Event '{name}' created with ID: {event_id}")
                st.session_state.selected_event = event_id
                st.experimental_rerun()

        st.markdown("---")
        st.subheader("All Events")
        events = db.get_all_events()
        for event in events:
            event_id, _, event_name, event_date, event_time, location, _ = event
            col1, col2 = st.columns([1, 4])
            with col1:
                if st.button("Edit", key=f"edit_{event_id}"):
                    st.session_state.update(selected_event=event_id)
                    st.experimental_rerun()
            with col2:
                st.write(f"**{event_name}** on {event_date.strftime('%Y-%m-%d')} at {location}")

# --- Event Insights ---
elif page == "Event Insights":
    st.header("Event Insights & Registrations")

    events = db.get_all_events()
    event_names = [e[2] for e in events]
    event_map = {e[2]: e[0] for e in events}

    if "selected_event" in st.session_state and st.session_state.selected_event is not None:
        selected_event_id = st.session_state.selected_event
        selected_event_name = db.get_event_by_id(selected_event_id)[2]
    else:
        selected_event_name = event_names[0] if event_names else None
        selected_event_id = event_map.get(selected_event_name)

    selected_event_name_sb = st.selectbox("Select an Event", event_names, index=event_names.index(selected_event_name) if selected_event_name else 0)
    selected_event_id = event_map.get(selected_event_name_sb)

    if selected_event_id:
        st.subheader(f"Insights for: {selected_event_name_sb}")
        
        insights = db.get_event_insights(selected_event_id)
        if insights and insights[0] > 0:
            total_attendees, total_revenue, avg_price, min_price, max_price = insights
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Attendees", total_attendees)
            with col2:
                st.metric("Total Revenue", f"${total_revenue:.2f}")
            with col3:
                st.metric("Average Ticket Price", f"${avg_price:.2f}")

            st.write(f"Min Ticket Price: ${min_price:.2f} | Max Ticket Price: ${max_price:.2f}")
            
            st.markdown("---")
            st.subheader("Registrations per Ticket Type")
            ticket_counts = db.get_ticket_type_counts(selected_event_id)
            if ticket_counts:
                st.bar_chart({t[0]: t[1] for t in ticket_counts})
            
            st.markdown("---")
            st.subheader("Registered Attendees")
            attendees = db.get_all_registered_attendees(selected_event_id)
            if attendees:
                attendee_df = st.DataFrame(attendees, columns=["Name", "Email", "Registration Date"])
            else:
                st.write("No attendees registered yet.")

        else:
            st.write("No registrations for this event yet.")
    else:
        st.write("No events to display insights for.")

db.close()