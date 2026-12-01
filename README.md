Paris Vélib' Mobility Analytics
A small data-analytics application that collects Vélib' Métropole station-availability snapshots, stores them in SQLite, analyses the latest snapshot with SQL, and presents the results in a browser dashboard.
Project scope: this is a learning and portfolio project. It analyses station availability, not individual bicycle trips or passenger journeys.

What it does
- Fetches station metadata and current bicycle/dock availability from the public Vélib' GBFS JSON feeds.
- Saves timestamped snapshots in a local SQLite database.
- Separates mechanical and electric bicycle counts when the feed provides that breakdown.
- Calculates basic indicators using SQL: station count, available bicycles, free docks, low-availability stations and stations with no free docks.
- Displays a searchable and filterable station table.
- Generates Matplotlib charts for the latest station comparison and the collected time series.
Dashboard preview
The dashboard is served locally by Python. After collecting data, open http://127.0.0.1:8000 in your browser.
Technology
- Python — feed collection, data validation, database operations and local web server.
- SQLite / SQL — persistent storage and analytical queries.
- Matplotlib — chart generation.
- HTML, CSS and JavaScript — dashboard interface and JSON API requests.
- Python standard library — HTTP requests, JSON parsing, date/time handling and the local server.
This implementation intentionally does not require Pandas, NumPy, Scikit-learn or Flask.
Requirements
- Python 3.10 or newer (use a Python version supported by the installed Matplotlib release).
- Internet access when collecting live data.
- A modern web browser.
Setup on Windows (VS Code)
Open this project folder in VS Code. In the VS Code terminal, select Command Prompt if PowerShell script activation is blocked.
1. Create a virtual environment:
   py -m venv .venv
2. Activate it in Command Prompt:
   .venv\Scripts\activate.bat
3. Install the chart dependency:
   python -m pip install -r requirements.txt
4. Collect the first live snapshot:
   python collector.py
5. Start the dashboard in the same terminal:
   python server.py
6. Open:
   http://127.0.0.1:8000
Keep the terminal running while you use the dashboard. Press Ctrl+C to stop the server.
Collect historical snapshots
The provider says its GBFS feeds are updated approximately every minute. To build your own time series, run the collector repeatedly. Open a second VS Code terminal, activate the virtual environment there, then run:
python collector.py --repeat --interval 60
This collects one snapshot every 60 seconds until you stop it with Ctrl+C. You can use a longer interval, such as 300 seconds (five minutes), to reduce collection frequency.

The collector and dashboard can run in separate terminals at the same time. SQLite is configured with a busy timeout to make concurrent local reads and writes more tolerant.
Project structure
paris-velib-mobility-analytics/
├── analytics.py            # SQL queries and summary indicators
├── charts.py               # Matplotlib charts
├── collector.py            # Live GBFS snapshot collector
├── config.py               # Feed URLs and project configuration
├── database.py             # SQLite schema and persistence
├── gbfs_client.py          # GBFS download and JSON validation
├── server.py               # Local dashboard server and JSON endpoints
├── requirements.txt
├── README.md
├── LICENSE
├── data/                   # Local SQLite database is created here
├── static/
│   ├── app.js
│   ├── index.html
│   └── styles.css
└── tests/
    └── test_core.py
Data source and interpretation
The application uses the public Vélib' Métropole GBFS endpoints:
- station_information.json — station identifiers, names, locations and capacity.
- station_status.json — current bicycle and free-dock availability.
- gbfs.json — feed discovery document.
The official Vélib' open-data documentation states that the feeds are available as JSON without an API key and are refreshed about once per minute. See the links below.

The live feed is a current-state feed, not a historical archive of all previous station states. This project creates its own history by saving snapshots when collector.py runs. A single snapshot is only a point-in-time observation. Reliable patterns require repeated collections over days or weeks and careful interpretation.
Indicator definitions
- Low availability: a station with two or fewer bicycles in the latest collected snapshot. This is a project-defined threshold, not an official Vélib' service classification.
- No free docks: a station reporting zero available return docks in the latest snapshot.
- Bicycles available: the sum of available mechanical and electric bicycles reported for the latest snapshot. The feed's total bicycle count is stored separately from its type breakdown.
- Historical total: the sum of bicycles available across the stations captured in one of this project's collection runs. It is not a trip count or a measure of journeys taken.
Run the tests
From the project root, with the virtual environment activated:
python -m unittest discover -s tests -v
The tests use small synthetic station records and a temporary SQLite database. They do not call the live API and do not write into your real data/velib.db file.
GitHub publishing checklist
Before publishing:
1. Run the tests and make sure they pass.
2. Run one live collection and open the dashboard.
3. Collect data repeatedly if you want to show a meaningful history chart.
4. Review the code and README so you can explain each part of the project.
5. Do not upload your local SQLite database (data/velib.db) or virtual environment (.venv/). They are excluded by .gitignore.
6. Add your own screenshots to the repository README after you have run the dashboard.
For an honest portfolio description, distinguish between the parts you implemented yourself and the parts you built with AI assistance. Your testing, debugging, modifications and explanations are part of your learning and contribution; do not claim independent authorship of generated code you have not yet reviewed or modified.
Licensing and attribution
The code in this repository is licensed under the MIT License (see LICENSE). That license applies to this project's code, not to third-party datasets.

Data licensing and attribution can differ between the Vélib' station-location dataset and the live availability dataset. Consult the current terms shown on the relevant official Vélib' and data.gouv.fr pages before redistributing raw data or substantial derived datasets. This project stores locally collected observations for analysis and is not affiliated with or endorsed by Vélib' Métropole.

Suggested attribution in presentations:
Data source: Vélib' Métropole open data (GBFS). Station information and availability are provided by the Vélib' Métropole service.

Useful links
- Official Vélib' GBFS open-data documentation
- GBFS discovery feed
- Station information feed
- Station status feed
- Vélib' live availability dataset on data.gouv.fr
