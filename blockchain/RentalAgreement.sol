// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

contract RentalAgreement {
    address public immutable landlord;
    address public immutable tenant;
    uint256 public immutable monthlyRent;
    uint256 public immutable securityDeposit;
    uint64 public immutable startDate;
    uint64 public immutable endDate;
    bool public active;
    bool public terminated;
    bool public depositSettled;
    uint256 public heldDeposit;

    uint256 private locked = 1;

    event Activated(address indexed tenant, uint256 deposit, uint256 timestamp);
    event RentPaid(address indexed tenant, address indexed landlord, uint256 amount, uint256 timestamp);
    event Terminated(address indexed by, uint256 timestamp);
    event DepositSettled(address indexed recipient, uint256 amount, uint256 timestamp);

    modifier nonReentrant() {
        require(locked == 1, "reentrant call");
        locked = 2;
        _;
        locked = 1;
    }

    modifier onlyLandlord() {
        require(msg.sender == landlord, "landlord only");
        _;
    }

    modifier onlyTenant() {
        require(msg.sender == tenant, "tenant only");
        _;
    }

    constructor(address tenant_, uint256 rent_, uint256 deposit_, uint64 start_, uint64 end_) {
        require(tenant_ != address(0) && tenant_ != msg.sender, "invalid tenant");
        require(rent_ > 0 && end_ > start_, "invalid terms");
        landlord = msg.sender;
        tenant = tenant_;
        monthlyRent = rent_;
        securityDeposit = deposit_;
        startDate = start_;
        endDate = end_;
    }

    function activate() external payable onlyTenant {
        require(!active && !terminated, "not pending");
        require(msg.value == securityDeposit, "exact deposit required");
        heldDeposit = msg.value;
        active = true;
        emit Activated(msg.sender, msg.value, block.timestamp);
    }

    function payRent() external payable onlyTenant nonReentrant {
        require(active && !terminated, "agreement inactive");
        require(msg.value == monthlyRent, "exact rent required");
        (bool sent, ) = payable(landlord).call{value: msg.value}("");
        require(sent, "rent transfer failed");
        emit RentPaid(tenant, landlord, msg.value, block.timestamp);
    }

    function terminate() external {
        require(msg.sender == landlord || msg.sender == tenant, "party only");
        require(active && !terminated, "agreement inactive");
        terminated = true;
        active = false;
        emit Terminated(msg.sender, block.timestamp);
    }

    function settleDeposit(bool refundTenant) external onlyLandlord nonReentrant {
        require(terminated && !depositSettled, "deposit unavailable");
        depositSettled = true;
        uint256 amount = heldDeposit;
        heldDeposit = 0;
        address recipient = refundTenant ? tenant : landlord;
        if (amount > 0) {
            (bool sent, ) = payable(recipient).call{value: amount}("");
            require(sent, "deposit transfer failed");
        }
        emit DepositSettled(recipient, amount, block.timestamp);
    }
}
