// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract RegPrivAccumulator {
    address public owner;
    bytes public currentAccumulator; // 2048-bit (256 bytes)
    
    uint256 public operationCounter;
    
    // 问责机制事件
    event AccumulatorUpdated(
        address indexed actor, 
        string action, // "ADD", "REVOKE", "DELETE"
        bytes oldAccumulator, 
        bytes newAccumulator, 
        bytes32 targetElement, 
        uint256 timestamp
    );
    
    // 跨链同步事件
    event CrossChainSyncInitiated(bytes32 stateHash, uint256 unlockTime);
    event CrossChainSyncConfirmed(bytes32 stateHash);

    uint256 public constant CROSS_CHAIN_DELAY = 12; // 12 seconds
    uint256 public crossChainSyncUnlockTime;
    bytes32 public pendingCrossChainState;

    constructor(bytes memory _initialAccumulator) {
        owner = msg.sender;
        currentAccumulator = _initialAccumulator;
    }

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }

    function updateAccumulator(string memory action, bytes memory newAcc, bytes32 targetElement) external onlyOwner {
        bytes memory oldAcc = currentAccumulator;
        currentAccumulator = newAcc;
        operationCounter++;
        emit AccumulatorUpdated(msg.sender, action, oldAcc, newAcc, targetElement, block.timestamp);
    }

    function initiateCrossChainSync(bytes32 _stateHash) external {
        crossChainSyncUnlockTime = block.timestamp + CROSS_CHAIN_DELAY;
        pendingCrossChainState = _stateHash;
        emit CrossChainSyncInitiated(_stateHash, crossChainSyncUnlockTime);
    }

    function confirmCrossChainSync() external {
        require(block.timestamp >= crossChainSyncUnlockTime, "Delay not met");
        bytes32 confirmedState = pendingCrossChainState;
        crossChainSyncUnlockTime = 0;
        pendingCrossChainState = 0x0;
        emit CrossChainSyncConfirmed(confirmedState);
    }
    
    function getAccumulator() external view returns (bytes memory) {
        return currentAccumulator;
    }
}
