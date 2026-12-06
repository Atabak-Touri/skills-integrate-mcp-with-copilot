# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Teacher-only sign up and unregister controls
- Public view of activities and current participants
- Teacher login with locally stored, hashed credentials

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Create a teacher account. The password is prompted securely and saved only as a salted hash in a local file that Git ignores:

   ```
   python -m src.create_teacher
   ```

3. Run the application from the repository root:

   ```
   uvicorn src.app:app --reload
   ```

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

Teacher accounts are stored in `src/teachers.json`, which is intentionally excluded from version control. Do not commit credentials or password hashes. Teacher sessions are held in memory and expire after eight hours; restarting the server logs teachers out.

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| GET    | `/auth/session`                                                   | Check whether the current browser session is logged in              |
| POST   | `/auth/session`                                                   | Log in with a teacher username and password                         |
| DELETE | `/auth/session`                                                   | Log out                                                             |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Teacher-only sign up for an activity                                |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Teacher-only unregister from an activity                          |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
