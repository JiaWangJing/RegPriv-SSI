// SPDX-License-Identifier: MIT
pragma solidity >=0.8.0 <0.9.0;

contract AttestationVerifier {
    address public owner;
    mapping(address => bool) public trustedVerifiers;
    mapping(address => mapping(uint256 => bool)) public usedNonces;

    bytes32 private constant DOMAIN_TYPEHASH = keccak256(
        "EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)"
    );
    bytes32 private constant ATTESTATION_TYPEHASH = keccak256(
        "Attestation(address subject,bytes32 claimHash,uint256 nonce,uint256 expiry)"
    );
    bytes32 private immutable DOMAIN_SEPARATOR;

    event VerifierAdded(address indexed verifier);
    event VerifierRemoved(address indexed verifier);
    event AttestationVerified(address indexed subject, bytes32 claimHash, uint256 nonce);

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    constructor() {
        owner = msg.sender;
        DOMAIN_SEPARATOR = keccak256(abi.encode(
            DOMAIN_TYPEHASH,
            keccak256("RegPrivSSI_Attestation"),
            keccak256("1"),
            block.chainid,
            address(this)
        ));
    }

    function addVerifier(address verifier) external onlyOwner {
        trustedVerifiers[verifier] = true;
        emit VerifierAdded(verifier);
    }

    function removeVerifier(address verifier) external onlyOwner {
        trustedVerifiers[verifier] = false;
        emit VerifierRemoved(verifier);
    }

    function verifyAttestation(
        address subject,
        bytes32 claimHash,
        uint256 nonce,
        uint256 expiry,
        bytes calldata signature
    ) external returns (bool) {
        require(block.timestamp <= expiry, "Expired");
        require(!usedNonces[subject][nonce], "Replay");

        bytes32 structHash = keccak256(abi.encode(
            ATTESTATION_TYPEHASH, subject, claimHash, nonce, expiry
        ));
        bytes32 digest = keccak256(abi.encodePacked("\x19\x01", DOMAIN_SEPARATOR, structHash));

        require(signature.length == 65, "Invalid sig length");
        bytes32 r; bytes32 s; uint8 v;
        assembly {
            r := calldataload(signature.offset)
            s := calldataload(add(signature.offset, 32))
            v := byte(0, calldataload(add(signature.offset, 64)))
        }
        if (v < 27) v += 27;
        require(v == 27 || v == 28, "Invalid v");

        address signer = ecrecover(digest, v, r, s);
        require(signer != address(0), "Invalid sig");
        require(trustedVerifiers[signer], "Untrusted verifier");

        usedNonces[subject][nonce] = true;
        emit AttestationVerified(subject, claimHash, nonce);
        return true;
    }
}
