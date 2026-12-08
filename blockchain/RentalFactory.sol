// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "./RentalAgreement.sol";

contract RentalFactory {
    struct RegisteredProperty {
        address landlord;
        bool registered;
    }

    address[] private agreements;
    mapping(address => bool) public isRentalAgreement;
    mapping(uint256 => RegisteredProperty) public properties;

    event RentalCreated(address indexed agreement, address indexed landlord, address indexed tenant, uint256 index);
    event PropertyRegistered(uint256 indexed propertyId, address indexed landlord);

    function registerProperty(uint256 propertyId) external {
        require(propertyId > 0, "invalid property id");
        require(!properties[propertyId].registered, "property already registered");
        properties[propertyId] = RegisteredProperty(msg.sender, true);
        emit PropertyRegistered(propertyId, msg.sender);
    }

    function createRental(address tenant, uint256 monthlyRent, uint256 deposit, uint64 startDate, uint64 endDate)
        external returns (address agreement)
    {
        RentalAgreement rental = new RentalAgreement(tenant, monthlyRent, deposit, startDate, endDate);
        agreement = address(rental);
        agreements.push(agreement);
        isRentalAgreement[agreement] = true;
        emit RentalCreated(agreement, msg.sender, tenant, agreements.length - 1);
    }

    function getAgreementCount() external view returns (uint256) {
        return agreements.length;
    }

    function getAgreements(uint256 offset, uint256 limit) external view returns (address[] memory result) {
        require(limit > 0 && limit <= 100, "invalid limit");
        if (offset >= agreements.length) return new address[](0);
        uint256 end = offset + limit;
        if (end > agreements.length) end = agreements.length;
        result = new address[](end - offset);
        for (uint256 i = offset; i < end; i++) result[i - offset] = agreements[i];
    }
}
