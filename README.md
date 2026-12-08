# SmartRent

A college-project rental management system built with Streamlit, SQLite, bcrypt, Plotly, Web3.py, and Solidity. The application opens in clearly labeled SQLite demo mode.



## Project layout

```text
app.py                       Streamlit entry point and role-based routing
config.py                    Local environment and paths
database/schema.sql          SQLite tables and foreign keys
database/db.py               Database setup, migrations, demo seed data
components/                  Shared navigation and UI helpers
pages/                       Login, dashboards, properties, agreements, contracts,
                             transactions, reports, and admin user management
blockchain/                  Solidity contracts and Web3.py verification service
utils/                       Authentication and formatting helpers
assets/styles.css            Shared dark SmartRent theme
tests/                        Database/authentication smoke tests
```

