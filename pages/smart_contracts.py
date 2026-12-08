import json
import re
from decimal import Decimal

import streamlit as st
import streamlit.components.v1 as components

from components.ui import page_header
from config import FACTORY_ADDRESS
from database.db import execute, query
from utils.helpers import money, short_wallet
from blockchain.web3_service import verify_transaction, network_status

RENTAL_ABI = [
    {"inputs": [], "name": "activate", "outputs": [], "stateMutability": "payable", "type": "function"},
    {"inputs": [], "name": "payRent", "outputs": [], "stateMutability": "payable", "type": "function"},
    {"inputs": [], "name": "terminate", "outputs": [], "stateMutability": "nonpayable", "type": "function"},
    {"inputs": [{"name": "refundTenant", "type": "bool"}], "name": "settleDeposit", "outputs": [], "stateMutability": "nonpayable", "type": "function"},
]
FACTORY_ABI = [
    {"inputs": [{"name": "propertyId", "type": "uint256"}], "name": "registerProperty", "outputs": [], "stateMutability": "nonpayable", "type": "function"},
    {"inputs": [{"name": "tenant", "type": "address"}, {"name": "monthlyRent", "type": "uint256"}, {"name": "deposit", "type": "uint256"}, {"name": "startDate", "type": "uint64"}, {"name": "endDate", "type": "uint64"}], "name": "createRental", "outputs": [{"name": "agreement", "type": "address"}], "stateMutability": "nonpayable", "type": "function"},
    {"anonymous": False, "inputs": [{"indexed": True, "name": "propertyId", "type": "uint256"}, {"indexed": True, "name": "landlord", "type": "address"}], "name": "PropertyRegistered", "type": "event"},
    {"anonymous": False, "inputs": [{"indexed": True, "name": "agreement", "type": "address"}, {"indexed": True, "name": "landlord", "type": "address"}, {"indexed": True, "name": "tenant", "type": "address"}, {"indexed": False, "name": "index", "type": "uint256"}], "name": "RentalCreated", "type": "event"},
]


def _factory_panel(agreement, rent_wei, deposit_wei):
        payload = json.dumps({
                "factory": FACTORY_ADDRESS,
                "abi": FACTORY_ABI,
                "propertyId": agreement["property_id"],
                "tenant": agreement["tenant_wallet"],
                "owner": agreement["owner_wallet"],
                "rent": rent_wei,
                "deposit": deposit_wei,
                "start": agreement["start_date"],
                "end": agreement["end_date"],
        })
        html = f"""<div style='font:14px sans-serif;background:#111820;color:#eaf0f7;padding:14px;border:1px solid #293441;border-radius:7px'>
        <button id='register' style='background:#18212d;color:white;border:1px solid #344356;border-radius:5px;padding:9px 13px;font-weight:600'>Register property on-chain</button>
        <button id='deploy' style='background:#3979e8;color:white;border:0;border-radius:5px;padding:9px 13px;font-weight:600;margin-left:6px'>Deploy agreement with MetaMask</button>
        <div id='result' style='margin-top:10px;color:#aab8ca'>Connect the registered landlord wallet to continue.</div>
        <script src='https://cdn.jsdelivr.net/npm/web3@4.16.0/dist/web3.min.js'></script>
        <script>
            const config={payload}; const result=document.getElementById('result');
            async function getFactory(){{
                if(!window.ethereum) throw Error('MetaMask was not detected.');
                await window.ethereum.request({{method:'eth_requestAccounts'}});
                const web3=new Web3(window.ethereum); const [account]=await web3.eth.getAccounts();
                if(!config.owner || account.toLowerCase()!==config.owner.toLowerCase()) throw Error('Connect the landlord wallet registered for this property.');
                return [web3,new web3.eth.Contract(config.abi,config.factory),account];
            }}
            document.getElementById('register').onclick=async()=>{{try{{
                const [web3,factory,account]=await getFactory();
                const tx=await factory.methods.registerProperty(config.propertyId).send({{from:account}});
                result.style.color='#53d493'; result.textContent='Property registration confirmed: '+tx.transactionHash;
            }}catch(e){{result.style.color='#f17b7b';result.textContent=e.message||'Property registration failed.';}}}};
            document.getElementById('deploy').onclick=async()=>{{try{{
                if(!/^0x[0-9a-fA-F]{{40}}$/.test(config.tenant)) throw Error('Add a valid tenant wallet address to the tenant account first.');
                const [web3,factory,account]=await getFactory();
                const start=Math.floor(Date.parse(config.start+'T00:00:00Z')/1000); const end=Math.floor(Date.parse(config.end+'T00:00:00Z')/1000);
                const tx=await factory.methods.createRental(config.tenant,config.rent,config.deposit,start,end).send({{from:account}});
                const deployed=tx.events.RentalCreated.returnValues.agreement;
                result.style.color='#53d493'; result.innerHTML='Contract deployed: <b>'+deployed+'</b><br>Transaction: '+tx.transactionHash+'<br>Copy the contract address into the app field below.';
            }}catch(e){{result.style.color='#f17b7b';result.textContent=e.message||'Contract deployment failed.';}}}};
        </script></div>"""
        components.html(html, height=150, scrolling=False)


def _wallet_panel(contract_address, rent_wei, deposit_wei):
    if not contract_address or "…" in contract_address:
        st.info("A deployed contract address is required before MetaMask can send an on-chain transaction.")
        return
    if not rent_wei:
        st.info("This contract has no recorded native-token payment amounts. Re-link it with its on-chain terms first.")
        return
    payload = json.dumps({"address": contract_address, "abi": RENTAL_ABI, "rent": rent_wei, "deposit": deposit_wei or "0"})
    html = f"""<div style='font:14px sans-serif;background:#111820;color:#eaf0f7;padding:14px;border:1px solid #293441;border-radius:7px'>
    <button id='connect' style='background:#3979e8;color:white;border:0;border-radius:5px;padding:9px 13px;font-weight:600'>Connect MetaMask</button>
    <span id='account' style='margin-left:10px;color:#aab8ca'>Wallet not connected</span><div id='result' style='margin-top:10px;color:#53d493'></div>
    <div style='display:flex;gap:8px;margin-top:12px;flex-wrap:wrap'><button id='payrent'>Pay rent</button><button id='deposit'>Pay deposit / activate</button><button id='terminate'>Terminate</button><button id='refund'>Refund deposit</button></div>
    <script src='https://cdn.jsdelivr.net/npm/web3@4.16.0/dist/web3.min.js'></script>
    <script>
      const config={payload}; let web3, contract, account;
      const result=document.getElementById('result');
    document.querySelectorAll('#payrent,#deposit,#terminate,#refund').forEach(b=>Object.assign(b.style,{{background:'#18212d',color:'#edf2f8',border:'1px solid #344356',borderRadius:'5px',padding:'8px 11px'}}));
      document.getElementById('connect').onclick=async()=>{{try{{if(!window.ethereum) throw Error('MetaMask was not detected.'); await window.ethereum.request({{method:'eth_requestAccounts'}}); web3=new Web3(window.ethereum); [account]=await web3.eth.getAccounts(); contract=new web3.eth.Contract(config.abi,config.address); document.getElementById('account').textContent=account; result.textContent='Wallet connected.';}}catch(e){{result.style.color='#f17b7b';result.textContent=e.message;}}}};
            async function send(method,args,value){{try{{if(!contract) throw Error('Connect MetaMask first.'); const tx=await contract.methods[method](...args).send({{from:account,value}}); const chain=Number(await web3.eth.getChainId()); const explorers={{1:'https://etherscan.io/tx/',11155111:'https://sepolia.etherscan.io/tx/',8453:'https://basescan.org/tx/',84532:'https://sepolia.basescan.org/tx/'}}; const base=explorers[chain]; result.style.color='#53d493'; result.innerHTML='Confirmed transaction: '+(base?'<a style="color:#78aaff" target="_blank" href="'+base+tx.transactionHash+'">'+tx.transactionHash+'</a>':tx.transactionHash);}}catch(e){{result.style.color='#f17b7b';result.textContent=e.message||'Transaction failed.';}}}}
            document.getElementById('payrent').onclick=()=>send('payRent',[],config.rent); document.getElementById('deposit').onclick=()=>send('activate',[],config.deposit); document.getElementById('terminate').onclick=()=>send('terminate',[],'0'); document.getElementById('refund').onclick=()=>send('settleDeposit',[true],'0');
        </script></div>"""
    components.html(html, height=180, scrolling=False)


def render_smart_contracts(user):
    page_header("Smart Contracts", "Rental agreements anchored to an Ethereum-compatible network.")
    status = network_status()
    if status["connected"]:
        st.success(f"Connected to {status['network']} via Web3 RPC.")
    else:
        st.info("DEMO MODE · No blockchain RPC configured. SQLite records are simulated and are not blockchain confirmations.")
    sql = "SELECT a.*,p.name AS property_name,p.landlord_id,l.name AS landlord_name,l.wallet_address AS owner_wallet,t.wallet_address AS tenant_wallet FROM rental_agreements a JOIN properties p ON p.id=a.property_id JOIN users l ON l.id=a.landlord_id JOIN users t ON t.id=a.tenant_id WHERE (a.status='Active' OR (a.status='Terminated' AND a.contract_address!=''))"
    params = ()
    if user["role"] == "landlord": sql += " AND a.landlord_id=?"; params = (user["id"],)
    if user["role"] == "tenant": sql += " AND a.tenant_id=?"; params = (user["id"],)
    agreements = query(sql + " ORDER BY a.id DESC", params)
    if not agreements:
        st.info("Active rental contracts will appear here after an agreement is activated.")
    for agreement in agreements:
        st.markdown(f"<div class='contract-card'><div style='display:flex;justify-content:space-between;align-items:center'><b>Contract #{agreement['id']:04d} · {agreement['property_name']}</b><span class='status-pill'>{agreement['status'].upper()}</span></div><div style='color:#94a1b1;margin-top:8px'>Property ID {agreement['property_id']} · Agreement #{agreement['id']}</div></div>", unsafe_allow_html=True)
        details = st.columns(4)
        details[0].markdown(f"**Owner wallet**  \n{short_wallet(agreement['owner_wallet'])}")
        details[1].markdown(f"**Tenant wallet**  \n{short_wallet(agreement['tenant_wallet'])}")
        details[2].markdown(f"**Monthly rent**  \n{money(agreement['monthly_rent'])}")
        details[3].markdown(f"**Security deposit**  \n{money(agreement['security_deposit'])}")
        details = st.columns(3)
        details[0].markdown(f"**Contract address**  \n{agreement['contract_address'] or 'Not deployed'}")
        details[1].markdown(f"**Start date**  \n{agreement['start_date']}")
        details[2].markdown(f"**End date**  \n{agreement['end_date']}")
        with st.expander("View contract and blockchain details"):
            st.code(f"Agreement #{agreement['id']}\nProperty: {agreement['property_name']} (ID {agreement['property_id']})\nStatus: {agreement['status']}\nContract address: {agreement['contract_address'] or 'Not deployed'}\nNetwork: {status['network'] or 'SQLite Demo'}", language="text")
            if not agreement["contract_address"] and FACTORY_ADDRESS:
                st.caption("USD lease amounts above are accounting values. Set separate on-chain amounts in the network's native coin.")
                rent_coin = st.number_input("On-chain monthly rent (native coin)", min_value=0.0, value=0.01, step=0.005, format="%.6f", key=f"coin_rent_{agreement['id']}")
                deposit_coin = st.number_input("On-chain security deposit (native coin)", min_value=0.0, value=0.01, step=0.005, format="%.6f", key=f"coin_deposit_{agreement['id']}")
                rent_wei = str(int(Decimal(str(rent_coin)) * 10**18))
                deposit_wei = str(int(Decimal(str(deposit_coin)) * 10**18))
                _factory_panel(agreement, rent_wei, deposit_wei)
                address = st.text_input("Deployed rental contract address", key=f"contract_address_{agreement['id']}", placeholder="0x…")
                if st.button("Save contract address", key=f"save_contract_{agreement['id']}"):
                    address = address.strip()
                    if rent_coin <= 0:
                        st.error("On-chain monthly rent must be greater than zero.")
                    elif not re.fullmatch(r"0x[0-9a-fA-F]{40}", address):
                        st.error("Enter the 42-character contract address returned by the deployment transaction.")
                    else:
                        execute("UPDATE rental_agreements SET contract_address=?,chain_rent_wei=?,chain_deposit_wei=? WHERE id=?", (address, rent_wei, deposit_wei, agreement["id"]))
                        st.success("Deployed contract address linked to this agreement.")
                        st.rerun()
            if agreement["chain_rent_wei"]:
                rent_coin = Decimal(agreement["chain_rent_wei"]) / Decimal(10**18)
                deposit_coin = Decimal(agreement["chain_deposit_wei"] or "0") / Decimal(10**18)
                st.caption(f"Contract terms: {rent_coin:f} native coin per month · {deposit_coin:f} native coin deposit")
            _wallet_panel(agreement["contract_address"], agreement["chain_rent_wei"], agreement["chain_deposit_wei"])
        hash_value = st.text_input("Transaction hash to verify", key=f"hash_{agreement['id']}", placeholder="0x…")
        if st.button("Verify transaction", key=f"verify_{agreement['id']}"):
            if not hash_value.startswith("0x") or len(hash_value) != 66:
                st.error("Enter a valid 32-byte transaction hash. Simulated transactions have no hash to verify.")
            else:
                result = verify_transaction(hash_value)
                if result is None:
                    st.error("Could not verify this transaction. Check RPC configuration and network.")
                elif result["status"] == 1:
                    st.success(f"Confirmed on {result['network']}. Block {result['block_number']}.")
                else:
                    st.error("Transaction was included but reverted.")
