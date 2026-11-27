const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("RegPrivAccumulator", function () {
  let accumulator;
  let owner, addr1;
  const initialAcc = 100;

  beforeEach(async function () {
    [owner, addr1] = await ethers.getSigners();
    const Factory = await ethers.getContractFactory("RegPrivAccumulator");
    accumulator = await Factory.deploy(initialAcc);
    if (accumulator.waitForDeployment) await accumulator.waitForDeployment();
    else await accumulator.deployed();
  });

  it("Should set the right owner and initial accumulator", async function () {
    expect(await accumulator.owner()).to.equal(owner.address);
    expect(await accumulator.getAccumulator()).to.equal(initialAcc);
  });

  it("Should allow owner to revoke and update accumulator", async function () {
    const y = 12345;
    const newAcc = 200;
    const updateToken = 999;

    await expect(
      accumulator.connect(owner).revokeCredential(y, newAcc, updateToken)
    )
      .to.emit(accumulator, "AccumulatorUpdated")
      .withArgs(0, newAcc, updateToken);

    expect(await accumulator.getAccumulator()).to.equal(newAcc);
    expect(await accumulator.getUpdateToken(0)).to.equal(updateToken);
  });

  it("Should fail if non-owner tries to revoke", async function () {
    await expect(
      accumulator.connect(addr1).revokeCredential(12345, 200, 999)
    ).to.be.revertedWith("Only issuer can revoke");
  });
});
