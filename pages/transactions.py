import pandas as pd
import streamlit as st

from components.ui import page_header
from database.db import execute, query
from utils.helpers import money, short_wallet
from blockchain.web3_service import verify_rental_payment


def render_transactions(user):
    page_header("Transactions", "Payment records and blockchain activity. Demo entries are simulated SQLite records, not on-chain confirmations.")
    if user["role"] == "tenant":
        eligible = query("SELECT a.*,p.name AS property_name,t.wallet_address AS tenant_wallet,l.wallet_address AS landlord_wallet FROM rental_agreements a JOIN properties p ON p.id=a.property_id JOIN users t ON t.id=a.tenant_id JOIN users l ON l.id=a.landlord_id WHERE a.tenant_id=? AND a.status='Active' AND a.contract_address!='' AND a.chain_rent_wei!=''", (user["id"],))
        if eligible:
            with st.expander("Verify and record a MetaMask payment", expanded=False):
                st.caption("Paste the real transaction hash shown by MetaMask. The app verifies the factory, lease contract, tenant wallet, method, and exact on-chain amount before recording it.")
                agreement_id = st.selectbox("Agreement", [a["id"] for a in eligible], format_func=lambda value: next(f"{a['property_name']} · agreement #{a['id']}" for a in eligible if a["id"] == value))
                tx_hash = st.text_input("MetaMask transaction hash", key="verified_tx_hash", placeholder="0x…")
                if st.button("Verify and save transaction", type="primary"):
                    agreement = next(a for a in eligible if a["id"] == agreement_id)
                    exists = query("SELECT id FROM blockchain_transactions WHERE transaction_hash=?", (tx_hash.strip(),))
                    if len(tx_hash.strip()) != 66 or not tx_hash.strip().startswith("0x"):
                        st.error("Enter a 32-byte transaction hash from MetaMask.")
                    elif exists:
                        st.warning("That transaction is already recorded.")
                    else:
                        verified = verify_rental_payment(tx_hash.strip(), agreement)
                        if not verified:
                            st.error("Verification failed. Check the RPC/network, transaction status, connected tenant, contract and exact amount.")
                        else:
                            execute("INSERT INTO blockchain_transactions(agreement_id,property_id,transaction_type,amount,sender_wallet,receiver_wallet,transaction_hash,network,currency,status) VALUES(?,?,?,?,?,?,?,?,?,'Confirmed')",
                                    (agreement_id, agreement["property_id"], verified["payment_type"], verified["amount_native"], verified["sender"], verified["receiver"], verified["hash"], verified["network"], "Native"))
                            st.success(f"Verified on {verified['network']} at block {verified['block_number']}.")
                            st.rerun()
    if user["role"] == "tenant":
        agreements = query("SELECT a.*,p.name AS property_name,l.wallet_address AS landlord_wallet FROM rental_agreements a JOIN properties p ON p.id=a.property_id JOIN users l ON l.id=a.landlord_id WHERE a.tenant_id=? AND a.status='Active'", (user["id"],))
        if agreements:
            with st.expander("Make a payment", expanded=True):
                with st.form("make_payment"):
                    agreement_id = st.selectbox("Active agreement", [a["id"] for a in agreements], format_func=lambda v: next(f"{a['property_name']} · agreement #{a['id']}" for a in agreements if a["id"] == v))
                    agreement = next(a for a in agreements if a["id"] == agreement_id)
                    deposit_row = query("SELECT status FROM security_deposits WHERE agreement_id=?", (agreement_id,))
                    deposit_status = deposit_row[0]["status"] if deposit_row else "Unpaid"
                    type_options = ["Rent"] + ([] if deposit_status in ("Held", "Refunded", "Released") else ["Security Deposit"])
                    payment_type = st.selectbox("Payment type", type_options)
                    amount = st.number_input("Amount ($)", min_value=0.0, value=float(agreement["monthly_rent"] if payment_type == "Rent" else agreement["security_deposit"]), step=50.0)
                    st.caption("Payment mode: SQLite DEMO. No wallet is charged and no transaction hash is generated.")
                    submit = st.form_submit_button("Record demo payment", type="primary")
                if submit:
                    if amount <= 0:
                        st.error("Payment amount must be greater than zero.")
                    else:
                        execute("INSERT INTO payments(agreement_id,property_id,payer_id,amount,payment_type,payment_status,transaction_hash) VALUES(?,?,?,?,?,'Simulated','')",
                                (agreement_id, agreement["property_id"], user["id"], amount, payment_type,))
                        execute("INSERT INTO blockchain_transactions(agreement_id,property_id,transaction_type,amount,sender_wallet,receiver_wallet,transaction_hash,network,status) VALUES(?,?,?,?,?,?,?,'SQLite Demo','Simulated')",
                                (agreement_id, agreement["property_id"], payment_type, amount, user.get("wallet_address", ""), agreement["landlord_wallet"], ""))
                        if payment_type == "Security Deposit":
                            execute("INSERT OR REPLACE INTO security_deposits(agreement_id,amount,status,transaction_hash,updated_at) VALUES(?,?,'Held','',CURRENT_TIMESTAMP)", (agreement_id, amount))
                        st.success("Demo payment recorded. It is not a blockchain transaction.")
                        st.rerun()
        else:
            st.info("An active agreement is needed before making rent or deposit payments.")

    if user["role"] in ("landlord", "admin"):
        deposits_sql = "SELECT d.*,a.tenant_id,a.landlord_id,a.property_id,p.name AS property_name,t.name AS tenant_name,t.wallet_address AS tenant_wallet,l.wallet_address AS landlord_wallet FROM security_deposits d JOIN rental_agreements a ON a.id=d.agreement_id JOIN properties p ON p.id=a.property_id JOIN users t ON t.id=a.tenant_id JOIN users l ON l.id=a.landlord_id WHERE d.status='Held' AND a.status='Terminated'"
        deposits = query(deposits_sql if user["role"] == "admin" else deposits_sql + " AND a.landlord_id=?", () if user["role"] == "admin" else (user["id"],))
        if deposits:
            st.subheader("Terminated agreement deposits")
            for deposit in deposits:
                cols = st.columns([2, 1, 1])
                cols[0].write(f"{deposit['property_name']} · {deposit['tenant_name']} · {money(deposit['amount'])}")
                choice = cols[1].selectbox("Settlement", ["Refund tenant", "Release to landlord"], key=f"settle_{deposit['id']}")
                if cols[2].button("Record settlement", key=f"settle_btn_{deposit['id']}"):
                    target = deposit["tenant_id"] if choice == "Refund tenant" else deposit["landlord_id"]
                    execute("UPDATE security_deposits SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", ("Refunded" if choice == "Refund tenant" else "Released", deposit["id"]))
                    execute("INSERT INTO payments(agreement_id,property_id,payer_id,amount,payment_type,payment_status,transaction_hash) VALUES(?,?,?,?,?,'Simulated','')", (deposit["agreement_id"], deposit["property_id"], target, deposit["amount"], "Refund"))
                    receiver = deposit["tenant_wallet"] if choice == "Refund tenant" else deposit["landlord_wallet"]
                    execute("INSERT INTO blockchain_transactions(agreement_id,property_id,transaction_type,amount,sender_wallet,receiver_wallet,transaction_hash,network,currency,status) VALUES(?,?,?,?,?,?,'','SQLite Demo','USD','Simulated')",
                            (deposit["agreement_id"], deposit["property_id"], "Refund" if choice == "Refund tenant" else "Deposit Release", deposit["amount"], deposit["landlord_wallet"], receiver))
                    st.success(f"{choice} recorded in demo mode only.")
                    st.rerun()

    sql = "SELECT bt.*,p.name AS property_name,a.id AS agreement FROM blockchain_transactions bt LEFT JOIN properties p ON p.id=bt.property_id LEFT JOIN rental_agreements a ON a.id=bt.agreement_id"
    params = ()
    if user["role"] == "landlord":
        sql += " WHERE p.landlord_id=?"; params = (user["id"],)
    elif user["role"] == "tenant":
        sql += " WHERE a.tenant_id=?"; params = (user["id"],)
    rows = query(sql + " ORDER BY bt.created_at DESC", params)
    st.subheader("Transaction history")
    if rows:
        st.dataframe(pd.DataFrame([{"Transaction ID": f"TX-{r['id']:05d}", "Agreement ID": r["agreement"] or "—", "Property": r["property_name"] or "—", "Type": r["transaction_type"], "Amount": f"{r['amount']:,.6f} native" if r["currency"] == "Native" else money(r["amount"]), "Sender": short_wallet(r["sender_wallet"]), "Receiver": short_wallet(r["receiver_wallet"]), "Transaction hash": r["transaction_hash"] or "Not on-chain", "Network": r["network"], "Date": r["created_at"], "Status": r["status"]} for r in rows]), use_container_width=True, hide_index=True)
    else:
        st.info("No transactions recorded yet.")
