# Student Productivity Planner

A web-based Student Productivity Planner built using Flask, SQLite, HTML, CSS, and JavaScript.

The application helps students organize their subjects, plan their study schedule, track progress, and stay informed about missed topics and weak subjects.

## Features

- User Signup and Login
- Forgot Password and Password Reset
- Add and manage subjects
- Set optional exam dates and marks
- Study plan generation
- Calendar-based study schedule
- Progress tracking
- Missed topic notifications
- Weak subject notifications
- Study streak tracking
- Indian public holiday integration
- Prevents exams from being scheduled on weekends and holidays
- User-specific data using SQLite

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Calendarific API

## Project Structure

```text
student-productivity/
│
├── static/
│   ├── script.js
│   └── style.css
│
├── templates/
│   ├── dashboard.html
│   ├── forgot_password.html
│   ├── index.html
│   ├── login.html
│   ├── reset_password.html
│   └── signup.html
│
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
