// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./PlonkVerifier.sol";

contract VCRegistry {
    PlonkVerifier public immutable plonkVerifier;
    
    // 发行者信任分
    mapping(address => uint256) public issuerTrustScores;
    
    // 审计日志结构
    struct AuditLog {
        address actor;
        bytes32 targetVC;
        string action; // "VERIFY", "REG_AUDIT", "JUDICIAL_AUTH"
        uint256 timestamp;
    }
    
    mapping(bytes32 => AuditLog[]) public vcAuditLogs;
    mapping(address => AuditLog[]) public actorAuditLogs;
    
    // 事件
    event TrustScoreUpdated(address indexed issuer, uint256 newScore);
    event VCAudited(address indexed verifier, bytes32 indexed vcHash, bool result);
    event JudicialAuthRequested(address indexed regulator, bytes32 targetVC, bytes32 authHash);

    constructor(address _plonkVerifier) {
        plonkVerifier = PlonkVerifier(_plonkVerifier);
    }

    // 1. 发行者注册与信任分
    function registerIssuer(address issuer, uint256 initialScore) external {
        issuerTrustScores[issuer] = initialScore;
        emit TrustScoreUpdated(issuer, initialScore);
    }

    // 2. VC 验证 (Plonk)
    function verifyVC(
        bytes32 vcHash,
        uint256[24] calldata proof, 
        uint256[3] calldata publicSignals
    ) external returns (bool) {
        bool isValid = plonkVerifier.verifyProof(proof, publicSignals);
        
        // 记录审计日志
        vcAuditLogs[vcHash].push(AuditLog({
            actor: msg.sender,
            targetVC: vcHash,
            action: "VERIFY",
            timestamp: block.timestamp
        }));
        
        emit VCAudited(msg.sender, vcHash, isValid);
        return isValid;
    }

    // 3. 一级监管审计 (记录审计请求)
    function requestAudit(bytes32 targetVC) external {
        actorAuditLogs[msg.sender].push(AuditLog({
            actor: msg.sender,
            targetVC: targetVC,
            action: "REG_AUDIT",
            timestamp: block.timestamp
        }));
    }

    // 4. 二级监管调查 (司法授权)
    function requestJudicialAuth(bytes32 targetVC, bytes32 judicialAuthHash) external {
        actorAuditLogs[msg.sender].push(AuditLog({
            actor: msg.sender,
            targetVC: targetVC,
            action: "JUDICIAL_AUTH",
            timestamp: block.timestamp
        }));
        emit JudicialAuthRequested(msg.sender, targetVC, judicialAuthHash);
    }
}
