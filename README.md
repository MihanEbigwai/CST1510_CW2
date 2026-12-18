# QuakeMaster

### Global Earthquake Exploration & Analytics

QuakeMaster is an interactive data science web application developed
using Python and Streamlit. It allows users to explore, visualise,
analyse and manage earthquake data obtained from the United States
Geological Survey (USGS).

The application combines statistical analysis, geographical
visualisation, database management, artificial intelligence and
user authentication within a single platform.

Developed as part of the CST1510 university coursework at
Middlesex University Mauritius.

## 1. Project Objectives

- Develop a functional data-driven web application using Python.
- Retrieve and process real-world data from an external API.
- Store and manage structured data using SQLite.
- Apply data science techniques to earthquake observations.
- Present information through interactive charts and maps.
- Implement user authentication and account security.
- Integrate artificial intelligence to support data exploration.

## 2. Features

### Authentication and Security

- User registration, login and logout.
- Password hashing using bcrypt.
- Password requirements checklist and strength indicator.
- Password confirmation and visibility controls.
- Five-minute account lockout after five failed login attempts.
- Secure password changes.
- Optional two-factor authentication (2FA).
- Microsoft Authenticator compatibility.
- Encrypted authenticator secrets.
- Single-use recovery codes.
- Protected pages and role-based permissions.

### Home Page

- Personalised welcome message.
- Total earthquake records.
- Average and maximum earthquake magnitudes.
- Average earthquake depth.
- Dataset date range.
- Recent earthquake observations.
- Earthquake frequency over time.
- Quick navigation to application features.

### Data Explorer

- Interactive earthquake data table.
- Search across dataset columns.
- Magnitude, depth and date filters.
- Ascending and descending sorting.
- Colour-coded earthquake magnitudes.
- Filtered CSV downloads.
- Missing value and duplicate detection.
- Data quality report.

### Analytics Dashboard

- Descriptive statistics.
- Magnitude distribution histogram.
- Depth distribution histogram.
- Earthquake frequency line chart.
- Magnitude category donut chart.
- Most recorded locations bar chart.
- Magnitude versus depth scatter plot.
- Pearson correlation heatmap.
- Automatically generated statistical insights.
- Interactive filters and statistical summary downloads.

### World Map

- Interactive geographical earthquake visualisation.
- Latitude and longitude coordinates.
- Colour-coded earthquake markers.
- Magnitude-based marker sizes.
- Earthquake information through interactive tooltips.
- Earthquake density heatmap.
- Location, magnitude and depth filters.

### Record Management

Administrators can perform CRUD operations:

- Create new earthquake records.
- Read existing observations.
- Update records through an editable table.
- Delete records with confirmation.

Input validation and parameterised SQL queries are used
to improve data integrity and security.

Records are classified according to their source:

| Source | Description |
|---|---|
| USGS | Imported observation with a USGS event ID |
| Manual | Record created through the application |
| Modified | Record edited through the application |
| Unknown | Older record with unconfirmed origin |

### AI Assistant

QuakeMaster integrates the GPT-OSS 120B model through Groq's
OpenAI-compatible API.

The assistant supports:

- Natural-language earthquake questions.
- Context from the application's earthquake dataset.
- Suggested statistical questions.
- Interactive chart generation.
- Local statistical answers without API usage.
- Persistent user-specific conversation history.
- Thumbs up and thumbs down feedback.
- Conversation deletion.

The AI can select predefined chart functions but cannot
execute arbitrary generated Python or SQL code.

### User Profiles

- Profile picture upload and removal.
- Account information.
- Account creation date, where available.
- Password management.
- Two-factor authentication settings.
- Recovery codes.

### Administration

- View registered users.
- Search user accounts.
- Assign user and administrator roles.
- Delete accounts with confirmation.
- Manage earthquake records.
- Review application ratings.
- Analyse AI assistant feedback.

### User Feedback

Authenticated users can rate application pages using a
five-star rating system. Ratings are stored in SQLite and
can be reviewed through the administrator dashboard.

## 3. Data Source

Earthquake data is obtained from the United States Geological
Survey (USGS) Earthquake Catalog API.

API endpoint:

https://earthquake.usgs.gov/fdsnws/event/1/query

The API returns earthquake observations in GeoJSON format.

The application initially requests up to 500 earthquake
records with a minimum magnitude of 2.5.

The retrieved observations are processed using Pandas,
saved as a CSV file and imported into an SQLite database.

### Dataset Attributes

| Attribute | Description |
|---|---|
| event_id | Unique USGS earthquake identifier |
| time | Date and time of the earthquake in UTC |
| place | Recorded geographical location |
| mag | Earthquake magnitude |
| mag_type | Type of magnitude measurement |
| depth_km | Earthquake depth in kilometres |
| significance | USGS earthquake significance indicator |
| tsunami | USGS tsunami-related flag |
| latitude | Geographical latitude |
| longitude | Geographical longitude |
| source | Origin or modification status of the record |

Some older records may contain missing geographical
coordinates or unknown source information.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Application logic |
| Streamlit | Web application interface |
| SQLite | Database management |
| Pandas | Data processing and statistical analysis |
| Requests | USGS API requests |
| Plotly | Interactive charts and visualisations |
| PyDeck | Geographical maps and heatmaps |
| Bcrypt | Password and recovery code hashing |
| OpenAI Python SDK | Connection to Groq's compatible API |
| Groq | AI inference provider |
| GPT-OSS 120B | AI language model |
| Pillow | Profile picture processing |
| PyOTP | Time-based one-time passwords |
| QRCode | Authenticator QR code generation |
| Cryptography | Authentication secret encryption |
| Pytest | Automated testing |
| Jinja2 | Pandas table styling support |

## 5. Project Structure

```text
CST1510_CW2/
│
├── main.py
├── fetch_data.py
├── load_data.py
├── requirements.txt
├── README.md
├── .gitignore
├── auth.py
│
├── DATA/
│   ├── raw.csv
│   └── app.db
│
├── assets/
│   └── logo.svg
│
├── app_model/
│   ├── __init__.py
│   ├── db.py
│   ├── schema.py
│   ├── users.py
│   ├── session.py
│   ├── records.py
│   ├── analytics.py
│   ├── ai.py
│   ├── feedback.py
│   ├── security.py
│   └── ui.py
│
├── pages/
│   ├── 1_Data.py
│   ├── 2_Dashboard.py
│   ├── 3_Manage.py
│   ├── 4_Ask_AI.py
│   ├── 5_World_Map.py
│   ├── 6_My_Profile.py
│   └── 7_Admin.py
│
├── tests/
│   └── test_project.py
│
└── .streamlit/
    ├── config.toml
    ├── secrets.toml.example
    └── secrets.toml
```

### Main Files

| File | Responsibility |
|---|---|
| main.py | Authentication, home page and navigation |
| fetch_data.py | Retrieves and cleans USGS earthquake data |
| load_data.py | Imports earthquake data into SQLite |
| db.py | Establishes database connections |
| schema.py | Creates and upgrades database tables |
| users.py | Registration, authentication and user management |
| session.py | Session management and page protection |
| records.py | Earthquake CRUD operations and validation |
| analytics.py | Reusable statistical calculations |
| ai.py | Groq integration, chart generation and chat history |
| feedback.py | Page ratings and feedback analysis |
| security.py | Two-factor authentication and recovery codes |
| ui.py | Reusable interface components |
| auth.py | Earlier terminal authentication exercise |
| test_project.py | Automated application tests |

## 6. Installation

### Prerequisites

- Python 3.10 or later is recommended.
- pip package manager.
- Internet connection for USGS data retrieval, online map
  backgrounds and Groq API requests.
- A Groq API key for full AI functionality.
- Microsoft Authenticator or another compatible authenticator
  application if two-factor authentication is required.

### Step 1: Clone the Repository

```bash
git clone https://github.com/MihanEbigwai/CST1510_CW2.git
cd CST1510_CW2
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

### Step 3: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Configure Application Secrets

Create a file named `secrets.toml` inside the `.streamlit`
directory using `secrets.toml.example` as a template.

```toml
AI_API_KEY = "YOUR_GROQ_API_KEY"
TOTP_ENCRYPTION_KEY = "YOUR_ENCRYPTION_KEY"
```

A Groq API key can be obtained from:

https://console.groq.com/

QuakeMaster uses the following AI configuration:

- Provider: Groq
- Model: openai/gpt-oss-120b
- Base URL: https://api.groq.com/openai/v1

The OpenAI Python SDK is used as a compatible API client.
Inference is performed by Groq, not the OpenAI API.

To generate a valid encryption key for two-factor authentication,
run:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copy the generated key into `TOTP_ENCRYPTION_KEY`.

Keep this key private and retain a secure backup. Losing or
changing the key can prevent existing authenticator secrets
from being decrypted.

The AI API key and encryption key should never be committed
to GitHub.

Without an AI API key, predefined local statistical questions
remain available.

Without an encryption key, new two-factor authentication
setup is unavailable.

### Step 5: Retrieve Earthquake Data

```bash
python fetch_data.py
```

This retrieves earthquake observations from USGS, processes
the returned JSON data and saves the cleaned dataset to:

```text
DATA/raw.csv
```

### Step 6: Initialise the Database

```bash
python load_data.py
```

This imports earthquake records into the SQLite database.

Existing local records and user accounts are preserved by
the updated data-loading process.

### Step 7: Launch QuakeMaster

```bash
python -m streamlit run main.py
```

Streamlit will open the application in a web browser.

The default local address is:

```text
http://localhost:8501
```

## 7. User Roles

QuakeMaster supports two account roles.

| Feature | User | Administrator |
|---|:---:|:---:|
| View home page | Yes | Yes |
| Explore earthquake data | Yes | Yes |
| View analytics dashboard | Yes | Yes |
| Use world map | Yes | Yes |
| Use AI assistant | Yes | Yes |
| Manage own profile | Yes | Yes |
| Enable 2FA | Yes | Yes |
| Submit feedback | Yes | Yes |
| Manage earthquake records | No | Yes |
| Manage other users | No | Yes |
| Assign account roles | No | Yes |
| Review application feedback | No | Yes |

New accounts receive the regular user role by default.

The first administrator account must be configured by the
local database owner. Existing administrators can then assign
roles through the Admin Panel.

## 8. Application Architecture

QuakeMaster separates data processing, database operations,
authentication and interface components into reusable
Python modules.

```text
USGS Earthquake API
         |
         v
   fetch_data.py
         |
         v
      raw.csv
         |
         v
    load_data.py
         |
         v
   SQLite Database
         |
         v
     app_model/
         |
         v
 Streamlit Interface
         |
         +-- Data Explorer
         +-- Analytics Dashboard
         +-- World Map
         +-- Record Management
         +-- AI Assistant
         +-- User Profiles
         +-- Admin Panel
```

This modular approach improves code organisation, readability,
maintainability and reusability.

## 9. Data Science Techniques

QuakeMaster applies several fundamental data science
techniques to earthquake observations.

### Data Collection

The Requests library retrieves earthquake observations from
the USGS API.

### Data Cleaning

Pandas is used to:

- Convert nested JSON into tabular data.
- Rename dataset columns.
- Extract geographical coordinates.
- Convert timestamps into readable dates.
- Convert numerical values into appropriate data types.
- Remove duplicate USGS event identifiers.
- Identify missing values.

### Descriptive Statistics

The application calculates:

- Mean.
- Median.
- Minimum and maximum.
- Standard deviation.
- Quartiles.
- Frequency counts.

### Correlation Analysis

Pearson correlation is used to investigate linear
relationships between earthquake magnitude, depth and
significance.

Correlation values range between -1 and +1.

Correlation does not establish causation.

### Geographical Analysis

Latitude and longitude coordinates are used to display
earthquake observations on an interactive world map.

Density heatmaps highlight concentrations of recorded
earthquake locations.

### Data Visualisation

Plotly and PyDeck are used to present numerical and
geographical information through interactive visualisations.

These techniques help users identify distributions, trends,
relationships, clusters and unusual observations.

## 10. Database Management

QuakeMaster uses SQLite as its relational database.

| Table | Purpose |
|---|---|
| users | User accounts and profile information |
| records | Earthquake observations |
| login_attempts | Failed login attempts and lockout times |
| chat_history | AI conversations and answer feedback |
| page_feedback | User ratings of application pages |
| two_factor | Encrypted authenticator secrets |
| recovery_codes | Hashed single-use recovery codes |

Database operations use SQL statements such as:

- SELECT
- INSERT
- UPDATE
- DELETE
- ALTER TABLE

Parameterised queries are used when passing user-provided
values into SQL statements.

## 11. Security

QuakeMaster implements several account security mechanisms.

### Password Hashing

Passwords are hashed using bcrypt before being stored
in the database.

Plain-text passwords are not intentionally stored.

### Account Lockout

Accounts are temporarily locked for five minutes following
five unsuccessful password authentication attempts.

Failed attempts are stored in SQLite so that restarting
the application does not automatically remove the lockout.

### Session Management

Streamlit session state tracks authentication information.

Protected pages verify that the user is authenticated and
that their account still exists.

### Role-Based Access Control

Administrative functionality is restricted to accounts
with administrator permissions.

Permission checks are applied to protected pages and
the corresponding management functions.

### Two-Factor Authentication

Optional two-factor authentication uses the Time-based
One-Time Password (TOTP) standard.

Users can scan a QR code using Microsoft Authenticator
or another compatible application.

The authenticator generates six-digit codes that normally
change every 30 seconds.

Authenticator secrets are encrypted using Fernet, while
recovery codes are hashed using bcrypt.

Users must complete the second authentication stage before
receiving access to protected application pages.

## 12. Testing

Automated tests are maintained in the `tests` directory.

Run the test suite using:

```bash
python -m pytest -v
```

Important areas to test include:

- Database connections.
- User registration and login.
- Password hashing and validation.
- Duplicate account prevention.
- Account lockout.
- Password changes.
- Earthquake record creation and modification.
- Administrator permissions.
- Two-factor authentication.
- Recovery code verification.
- AI assistant responses.
- Feedback persistence.

Manual testing is also required for interface functionality,
map rendering, external API requests and navigation.

### Compatibility with Original Coursework Tests

The original Week 12 automated tests have been retained to preserve the coursework's initial testing framework.

During the development of QuakeMaster, the AI assistant was extended to support structured JSON responses, interactive chart generation and more detailed dataset summaries.

Consequently, some original AI tests may fail because they expect the earlier plain-text response format rather than the updated structured response format.

These compatibility differences are a result of intentional changes to the application's functionality. 

The original tests have not been modified.

## 13. Limitations

QuakeMaster is an educational data science application
rather than a production-grade earthquake monitoring system.

- The initial dataset represents a limited selection of
  earthquake observations.
- Earthquake records may contain missing or incomplete values.
- Older records may not contain geographical coordinates.
- Historical earthquake frequency does not predict future
  earthquake occurrence.
- Density heatmaps represent observation concentration,
  not earthquake hazard or risk.
- AI-generated responses may contain inaccuracies.
- AI-generated charts use predefined plotting functions.
- Previously stored AI charts are regenerated using the
  current dataset.
- External APIs and online map services depend on internet
  connectivity and service availability.
- SQLite is suitable for this coursework project but may
  require replacement for larger multi-user deployments.
- The password strength indicator measures password
  requirement completion rather than estimated entropy.
- Password requirement indicators update when Streamlit
  receives the input, not necessarily after every keystroke.
- The second-stage 2FA attempt limit is session-based.
- Existing security features require further testing before
  use in a production environment.

## 14. Future Improvements

Potential improvements include:

- Scheduled earthquake data updates.
- More extensive historical earthquake datasets.
- Improved data provenance and record modification history.
- Advanced geographical analysis.
- Additional statistical visualisations.
- AI text-to-speech.
- Account recovery improvements.
- Persistent second-factor rate limiting.
- Improved automated testing and deployment.

## 15. References

- USGS Earthquake Catalog API:
  https://earthquake.usgs.gov/fdsnws/event/1/

- Python:
  https://docs.python.org/3/

- Streamlit:
  https://docs.streamlit.io/

- Pandas:
  https://pandas.pydata.org/docs/

- SQLite:
  https://www.sqlite.org/docs.html

- Plotly:
  https://plotly.com/python/

- PyDeck:
  https://deckgl.readthedocs.io/

- Groq:
  https://console.groq.com/docs/

- PyOTP:
  https://pyauth.github.io/pyotp/

- Cryptography:
  https://cryptography.io/

- Deployement Link:
  https://quakemaster.streamlit.app/

## 16. Author

**Joe-Ebigwai Oronmihan David**

Student ID: M01143303

BSc Data Science and Artificial Intelligence

Middlesex University Mauritius

Module: CST1510

Coursework 2

Academic Year: 2026/2027

---

QuakeMaster — Explore, Analyse, Understand.

Developed for academic and educational purposes.