require("@nomicfoundation/hardhat-ethers");

module.exports = {
  solidity: "0.8.20",
  networks: {
    localhost: {
      url: "http://127.0.0.1:8545",
      chainId: 31337  // 🔑 改为 Hardhat 默认链 ID
    },
    hardhat: {
      chainId: 31337
    }
  }
};
