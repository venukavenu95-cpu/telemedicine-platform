# Telemedicine Platform (Django & MySQL)

Full-stack telemedicine web application built with Django and MySQL.

## Task Details
• Task ID: PY-HC-005
• Student Code: DAS-HC-005
• Company: Data Alcott Systems
• Industry: Healthcare / Telemedicine
• Database: MySQL
• Task Link: https://www.freeinternships.in/blog/

## Features
• Doctor and patient registration and authentication
• Appointment scheduling
• Video consultations
• Prescription management
• Patient monitoring
• Secure messaging
• Payment integration
• Review system
• Django Admin interface

## Database Dump
• Includes database.sql in the repository root.

## Setup Instructions

1.Open the project folder in PowerShell (D:\telemedicine).

2.Create and activate a virtual environment:
   python -m venv venv
   .\venv\Scripts\Activate.ps1

3.Install dependencies:
   pip install -r requirements.txt

4.Create the MySQL database and import database.sql.

5.Update Django database settings to match your MySQL credentials.

6.Run migrations and start the server:
   python manage.py migrate
   python manage.py runserver