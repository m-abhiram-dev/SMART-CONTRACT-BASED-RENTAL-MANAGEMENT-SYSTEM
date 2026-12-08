# SmartRent

A college-project rental management system built with Streamlit, SQLite, bcrypt, Plotly, Web3.py, and Solidity. The application opens in clearly labeled SQLite demo mode; no demo payment is broadcast to a blockchain and no simulated transaction is assigned a hash.

## Run locally

```powershell
cd smart_rent
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

Open the URL printed by Streamlit (usually `http://localhost:8501`). SQLite creates `data/smartrent.sqlite3` and inserts sample data on first launch. Demo passwords are for local demonstration only; change or remove these accounts before exposing the app to a network.

## Demo accounts

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@smartrent.demo` | `Admin123!` |
| Landlord | `landlord@smartrent.demo` | `Landlord123!` |
| Tenant | `tenant@smartrent.demo` | `Tenant123!` |
| Tenant | `tenant2@smartrent.demo` | `Tenant123!` |

Self-registration supports landlord and tenant accounts. Passwords are stored as bcrypt hashes. Admins can update user roles, account access, and wallet addresses.

## Demo mode

Create and manage properties and agreements, record simulated rent/deposit actions, and view reports without a blockchain node. Demo rows use the `SQLite Demo` network, `Simulated` status, and an empty transaction hash. USD bookkeeping payments are kept separate from native-token blockchain transactions.

## Optional EVM / MetaMask setup

1. Start a local EVM node (Anvil/Hardhat) or use a test network such as Sepolia. Keep the node's RPC endpoint private where applicable.
2. Compile and deploy `blockchain/RentalFactory.sol` with Solidity 0.8.24 (for example, in Remix with the connected test wallet). `RentalAgreement.sol` is imported by the factory.
3. Copy `.env.example` to `.env`, then set `CHAIN_RPC_URL` to the same network's RPC URL and `FACTORY_ADDRESS` to the deployed factory address. Restart Streamlit.
4. In Admin > User Management, set the landlord and tenant wallet addresses. The landlord wallet must deploy that landlord's lease; the tenant wallet must authorize its rent/deposit calls.
5. Create and activate an agreement in the app. In Smart Contracts, enter the on-chain rent and deposit in the network's native coin separately from the agreement's USD accounting amounts, deploy with MetaMask, and save the returned child-contract address.
6. The tenant can use MetaMask to activate/pay rent. The contract holds the deposit in escrow and only the landlord can settle it after termination. Paste a real MetaMask rent/deposit transaction hash into Transactions to verify and record it; verification checks factory membership, contract address, tenant, method, and exact wei amount.

MetaMask signs transactions in the browser. The app does not request or store private keys. If Web3.py or an RPC is unavailable, the rest of the app remains usable in demo mode. Contract deployment and use are for local/test networks; the Solidity contracts have not undergone a professional security audit and must not be used to hold real funds.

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

## Tests

```powershell
python -m unittest discover -s tests -v
```

The tests use a temporary SQLite database and do not touch the live demo database.
