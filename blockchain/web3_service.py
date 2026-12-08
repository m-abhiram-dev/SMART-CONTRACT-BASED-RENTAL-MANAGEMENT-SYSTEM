from config import CHAIN_RPC_URL, FACTORY_ADDRESS

try:
    from web3 import Web3
except ImportError:
    Web3 = None


def network_status():
    if not CHAIN_RPC_URL or Web3 is None:
        return {"connected": False, "network": ""}
    try:
        web3 = Web3(Web3.HTTPProvider(CHAIN_RPC_URL, request_kwargs={"timeout": 4}))
        if not web3.is_connected():
            return {"connected": False, "network": ""}
        chain_id = web3.eth.chain_id
        names = {1: "Ethereum Mainnet", 5: "Goerli", 11155111: "Sepolia", 31337: "Local Anvil/Hardhat"}
        return {"connected": True, "network": names.get(chain_id, f"EVM chain {chain_id}"), "chain_id": chain_id}
    except Exception:
        return {"connected": False, "network": ""}


def verify_transaction(transaction_hash):
    if not CHAIN_RPC_URL or Web3 is None:
        return None
    try:
        web3 = Web3(Web3.HTTPProvider(CHAIN_RPC_URL, request_kwargs={"timeout": 8}))
        if not web3.is_connected():
            return None
        receipt = web3.eth.get_transaction_receipt(Web3.to_hex(hexstr=transaction_hash))
        chain_id = web3.eth.chain_id
        return {"status": receipt.status, "block_number": receipt.blockNumber, "network": f"EVM chain {chain_id}"}
    except Exception:
        return None


def verify_rental_payment(transaction_hash, agreement):
    if not CHAIN_RPC_URL or Web3 is None or not FACTORY_ADDRESS:
        return None
    try:
        web3 = Web3(Web3.HTTPProvider(CHAIN_RPC_URL, request_kwargs={"timeout": 8}))
        if not web3.is_connected() or not Web3.is_address(agreement["contract_address"]):
            return None
        factory_abi = [{"inputs": [{"name": "", "type": "address"}], "name": "isRentalAgreement", "outputs": [{"name": "", "type": "bool"}], "stateMutability": "view", "type": "function"}]
        factory = web3.eth.contract(address=Web3.to_checksum_address(FACTORY_ADDRESS), abi=factory_abi)
        if not factory.functions.isRentalAgreement(Web3.to_checksum_address(agreement["contract_address"])).call():
            return None
        tx_hash = Web3.to_hex(hexstr=transaction_hash)
        transaction = web3.eth.get_transaction(tx_hash)
        receipt = web3.eth.get_transaction_receipt(tx_hash)
        if receipt.status != 1 or not transaction.to or transaction.to.lower() != agreement["contract_address"].lower():
            return None
        tenant_wallet = agreement["tenant_wallet"]
        if not Web3.is_address(tenant_wallet) or transaction["from"].lower() != tenant_wallet.lower():
            return None
        input_data = Web3.to_hex(transaction["input"])[:10].lower()
        activate_selector = "0x" + Web3.keccak(text="activate()")[:4].hex()
        rent_selector = "0x" + Web3.keccak(text="payRent()")[:4].hex()
        if input_data == activate_selector:
            payment_type, expected = "Security Deposit", int(agreement["chain_deposit_wei"] or "0")
        elif input_data == rent_selector:
            payment_type, expected = "Rent", int(agreement["chain_rent_wei"] or "0")
        else:
            return None
        if expected <= 0 or int(transaction["value"]) != expected:
            return None
        chain_id = web3.eth.chain_id
        network = {1: "Ethereum Mainnet", 11155111: "Sepolia", 31337: "Local Anvil/Hardhat", 8453: "Base", 84532: "Base Sepolia"}.get(chain_id, f"EVM chain {chain_id}")
        receiver = agreement["contract_address"] if payment_type == "Security Deposit" else agreement["landlord_wallet"]
        return {
            "hash": tx_hash,
            "status": receipt.status,
            "block_number": receipt.blockNumber,
            "network": network,
            "payment_type": payment_type,
            "amount_native": expected / 10**18,
            "sender": transaction["from"],
            "receiver": receiver,
        }
    except Exception:
        return None
