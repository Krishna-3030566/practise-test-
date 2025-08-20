# backend_fin.py

import psycopg2
from psycopg2 import OperationalError
from datetime import datetime

class Backend:
    def __init__(self, dbname, user, password, host="localhost"):
        try:
            # Updated dbname to 'db1'
            self.conn = psycopg2.connect(dbname=dbname, user=user, password=password, host=host)
            self.cur = self.conn.cursor()
            self.initialize_db()
            print("Database connection successful.")
        except OperationalError as e:
            print(f"Error connecting to the database: {e}")
            raise e

    def initialize_db(self):
        """Creates tables if they don't exist and ensures a user profile exists."""
        try:
            # Check if tables exist before creating them
            self.cur.execute("SELECT 1 FROM information_schema.tables WHERE table_name = 'users'")
            if not self.cur.fetchone():
                print("Creating database schema...")
                # The DDL from the previous response should be in a file named schema.sql
                with open('schema.sql', 'r') as f:
                    self.cur.execute(f.read())
                self.conn.commit()

            # Ensure there's a default user to manage events
            self.cur.execute("SELECT user_id FROM users")
            if self.cur.fetchone() is None:
                self.cur.execute("INSERT INTO users (name, email) VALUES (%s, %s)", ('Event Manager', 'manager@example.com'))
                self.conn.commit()
                print("Default user created.")

        except FileNotFoundError:
            print("Schema file 'schema.sql' not found. Please create it first with the DDL.")
        except Exception as e:
            self.conn.rollback()
            print(f"Error initializing database: {e}")

    # --- CRUD for Events ---
    def create_event(self, user_id, name, date, time, location, description):
        self.cur.execute("""
            INSERT INTO events (user_id, event_name, event_date, event_time, location, description) 
            VALUES (%s, %s, %s, %s, %s, %s) RETURNING event_id
        """, (user_id, name, date, time, location, description))
        event_id = self.cur.fetchone()[0]
        self.conn.commit()
        return event_id

    def get_all_events(self):
        self.cur.execute("SELECT * FROM events ORDER BY event_date DESC")
        return self.cur.fetchall()

    def get_event_by_id(self, event_id):
        self.cur.execute("SELECT * FROM events WHERE event_id = %s", (event_id,))
        return self.cur.fetchone()

    def update_event(self, event_id, name, date, time, location, description):
        self.cur.execute("""
            UPDATE events SET event_name = %s, event_date = %s, event_time = %s, location = %s, description = %s 
            WHERE event_id = %s
        """, (name, date, time, location, description, event_id))
        self.conn.commit()

    def delete_event(self, event_id):
        self.cur.execute("DELETE FROM events WHERE event_id = %s", (event_id,))
        self.conn.commit()

    # --- CRUD for Tickets ---
    def create_ticket(self, event_id, ticket_type, price, quantity):
        self.cur.execute("""
            INSERT INTO tickets (event_id, ticket_type, price, quantity_available) 
            VALUES (%s, %s, %s, %s)
        """, (event_id, ticket_type, price, quantity))
        self.conn.commit()

    def get_tickets_by_event(self, event_id):
        self.cur.execute("SELECT * FROM tickets WHERE event_id = %s", (event_id,))
        return self.cur.fetchall()

    def update_ticket(self, ticket_id, ticket_type, price, quantity_available):
        self.cur.execute("""
            UPDATE tickets SET ticket_type = %s, price = %s, quantity_available = %s 
            WHERE ticket_id = %s
        """, (ticket_type, price, quantity_available, ticket_id))
        self.conn.commit()

    def delete_ticket(self, ticket_id):
        self.cur.execute("DELETE FROM tickets WHERE ticket_id = %s", (ticket_id,))
        self.conn.commit()

    # --- CRUD for Registrations ---
    def register_attendee(self, event_id, ticket_id, name, email):
        self.cur.execute("UPDATE tickets SET quantity_sold = quantity_sold + 1 WHERE ticket_id = %s", (ticket_id,))
        self.cur.execute("""
            INSERT INTO registrations (event_id, ticket_id, attendee_name, attendee_email) 
            VALUES (%s, %s, %s, %s)
        """, (event_id, ticket_id, name, email))
        self.conn.commit()

    def get_registrations_by_event(self, event_id, ticket_type=None):
        query = """
            SELECT r.*, t.ticket_type, t.price
            FROM registrations r
            JOIN tickets t ON r.ticket_id = t.ticket_id
            WHERE r.event_id = %s
        """
        params = [event_id]
        if ticket_type:
            query += " AND t.ticket_type = %s"
            params.append(ticket_type)
        self.cur.execute(query, tuple(params))
        return self.cur.fetchall()

    def get_user_id(self):
        self.cur.execute("SELECT user_id FROM users LIMIT 1")
        return self.cur.fetchone()[0]

    # --- Business Insights ---
    def get_event_insights(self, event_id):
        self.cur.execute("""
            SELECT 
                COUNT(r.registration_id) AS total_attendees,
                SUM(t.price) AS total_revenue,
                AVG(t.price) AS avg_ticket_price,
                MIN(t.price) AS min_ticket_price,
                MAX(t.price) AS max_ticket_price
            FROM registrations r
            JOIN tickets t ON r.ticket_id = t.ticket_id
            WHERE r.event_id = %s
        """, (event_id,))
        return self.cur.fetchone()

    def get_ticket_type_counts(self, event_id):
        self.cur.execute("""
            SELECT t.ticket_type, COUNT(r.registration_id) as count
            FROM registrations r
            JOIN tickets t ON r.ticket_id = t.ticket_id
            WHERE r.event_id = %s
            GROUP BY t.ticket_type
        """, (event_id,))
        return self.cur.fetchall()

    def get_all_registered_attendees(self, event_id):
        self.cur.execute("""
            SELECT attendee_name, attendee_email, registration_date
            FROM registrations
            WHERE event_id = %s
            ORDER BY registration_date
        """, (event_id,))
        return self.cur.fetchall()

    def close(self):
        if self.conn:
            self.cur.close()
            self.conn.close()
            print("Database connection closed.")