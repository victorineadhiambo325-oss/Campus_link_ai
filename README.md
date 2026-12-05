# Campus Link AI

A role-based web platform connecting university students, lecturers, and administrators around campus attachments, internships, and academic opportunities.

## Features

- *Role-Based Authentication:* Secure registration and login routing users to their respective dashboards (Student, Lecturer, or Admin).
- *Student Dashboard:* Browse available campus opportunities with match indicators, submit one-click applications, and track live application statuses (Pending, Approved, Rejected).
- *Lecturer Dashboard:* Post new campus opportunities, review incoming student applications, and approve or reject candidates.
- *Admin Dashboard:* Monitor system-wide metrics across registered users, opportunities, and applications.

## Tech Stack

- *Backend:* Python, Flask
- *Database:* MariaDB / MySQL (via XAMPP)
- *Frontend:* HTML5, CSS3, Jinja2 Templates

## Project Structure

```text
Campus_link_ai/
├── app.py              # Main Flask application and routes
├── config.py           # Application configuration
├── db.py               # Database connection helper
├── database/           # SQL schema and database setup files
├── services/           # Business logic and matching helpers
├── static/             # CSS stylesheets and static assets
└── templates/          # Jinja2 HTML templates (dashboards & auth pages)